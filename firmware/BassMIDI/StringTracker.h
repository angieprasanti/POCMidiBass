// =====================================================================
//  StringTracker.h  -  per-string pitch tracker for a hexaphonic bass
// ---------------------------------------------------------------------
//  Portable C++ (no Arduino dependencies) so the exact same code runs on
//  the Teensy and in a desktop test.
//
//  Signal chain per string:
//     raw sample -> DC blocker -> 4th-order Butterworth low-pass
//                -> ring buffer -> envelope (sliding block max)
//                -> state machine (IDLE / ATTACK / SOUNDING)
//                -> progressive YIN pitch detector + octave check
//                -> MIDI-style events (NOTE_ON / NOTE_OFF)
//
//  Kept simple: notes are always rounded to the nearest semitone. There is
//  no pitch-bend output and no drop-tuning allowance (a 1-semitone margin
//  below the open string covers a slightly flat string).
//  Each string has its own trigger threshold (set from noise calibration).
//
//  "Progressive" means that right after a pluck we try to detect the
//  pitch on whatever audio we have so far (a few ms) and keep retrying
//  every 2 ms with a longer window until we are confident.  High notes
//  therefore trigger very fast; low B needs ~1.5-2 periods (unavoidable
//  physics: one period of B0 is 32 ms).
// =====================================================================
#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>

namespace bassmidi {

static const float kSampleRate = 5000.0f;   // per string, Hz
static const int   kRing       = 1024;      // ring buffer length (power of 2)
static const int   kRingMask   = kRing - 1;
static const int   kMaxWin     = 400;       // longest analysis window (80 ms)
static const int   kHop        = 10;        // envelope/state hop (2 ms)
static const int   kMaxStrings = 6;

inline float midiToHz(float m) { return 440.0f * powf(2.0f, (m - 69.0f) / 12.0f); }
inline float hzToMidi(float f) { return 69.0f + 12.0f * log2f(f / 440.0f); }
template <typename T> inline T clampv(T v, T lo, T hi) { return v < lo ? lo : (v > hi ? hi : v); }

struct Event {
  enum Type : uint8_t { NONE = 0, NOTE_ON, NOTE_OFF };
  Type    type = NONE;
  uint8_t string = 0;
  uint8_t note = 0;
  uint8_t velocity = 0;
  bool    fresh = false;    // NOTE_ON caused by a pluck (vs legato change)
};

static const int kTuneMarginSemis = 1;   // pitch range starts this far below the open string

struct TrackerConfig {
  // Pluck detection level (1.0 = ADC full scale). Each string multiplies
  // this by its own threshold (StringTracker::setThreshold), so the firmware
  // uses it as the global sensitivity knob.
  float onThreshold   = 0.020f;
  float offRatio      = 0.50f;  // note off when env < onThreshold * offRatio
  float yinThreshold  = 0.15f;  // YIN absolute threshold
  float yinReject     = 0.40f;  // worse than this = "no pitch" in this frame
  float strongAper    = 0.08f;  // accept a first estimate instantly if this clean
  float changeSemis   = 0.70f;  // quantized mode: deviation that counts as new note
  int   changeFrames  = 3;      // consecutive frames that must agree on a new note
  float velRangeDb    = 36.0f;  // dynamic range mapped onto velocity 1..127
  float reattackRatio = 1.7f;   // amplitude jump that counts as a re-pluck
  float kWin          = 0.55f;  // max lag as fraction of window (YIN needs ~0.5)
  int   attackSkip    = 10;     // samples of pluck transient to ignore (2 ms)
  int   attackTimeout = 750;    // give up finding a pitch after 150 ms
  int   lostTimeout   = 300;    // note off after 60 ms of no stable pitch
  int   fretCount     = 24;
};

// ---------------------------------------------------------------------
struct Biquad {
  float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
  void lowpass(float fc, float fs, float q) {
    float w0 = 2.0f * (float)M_PI * fc / fs;
    float c = cosf(w0), s = sinf(w0), alpha = s / (2.0f * q);
    float a0 = 1.0f + alpha;
    b0 = (1.0f - c) * 0.5f / a0; b1 = (1.0f - c) / a0; b2 = b0;
    a1 = -2.0f * c / a0;          a2 = (1.0f - alpha) / a0;
    z1 = z2 = 0;
  }
  inline float process(float x) {
    float y = b0 * x + z1;
    z1 = b1 * x - a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
  }
};

// ---------------------------------------------------------------------
class StringTracker {
 public:
  enum State : uint8_t { IDLE = 0, ATTACK, SOUNDING };

  void init(int index, int openNote, const TrackerConfig* cfg) {
    idx_ = index; open_ = openNote; cfg_ = cfg;
    float minHz = midiToHz((float)(openNote - kTuneMarginSemis));
    float maxHz = midiToHz((float)(openNote + cfg->fretCount + 1));
    tauMax_ = (int)ceilf(kSampleRate / minHz) + 2;
    if (tauMax_ > kMaxWin / 2 - 2) tauMax_ = kMaxWin / 2 - 2;
    tauMin_ = (int)floorf(kSampleRate / maxHz) - 1;
    if (tauMin_ < 2) tauMin_ = 2;
    float fc = maxHz * 1.3f;
    if (fc > kSampleRate * 0.4f) fc = kSampleRate * 0.4f;
    lp1_.lowpass(fc, kSampleRate, 0.5412f);   // 4th-order Butterworth
    lp2_.lowpass(fc, kSampleRate, 1.3066f);
    dcR_ = 1.0f - 2.0f * (float)M_PI * 12.0f / kSampleRate;
    // envelope window: >= 1.1 periods of the lowest note, in hops
    // envelope = max |x| over a bit more than one period
    envBlocksIdle_ = blocksFor(kSampleRate / minHz);
    envBlocks_ = envBlocksIdle_;
    // analysis window needed to see the lowest note on this string
    winNeeded_ = (int)(tauMax_ / 0.5f) + 4;
    if (winNeeded_ > kMaxWin) winNeeded_ = kMaxWin;
    reset();
  }

  void reset() {
    memset(ring_, 0, sizeof(ring_));
    memset(blockMax_, 0, sizeof(blockMax_));
    w_ = 0; hopPos_ = 0; curMax_ = 0; env_ = 0; envPrev_ = 0; bmIdx_ = 0;
    dcX_ = dcY_ = 0; state_ = IDLE; armed_ = true; note_ = -1; inLegato_ = false;
    medN_ = 0; analyseToggle_ = 0;
  }

  // Feed one sample (normalized, roughly -1..+1).  Writes up to 3 events
  // into `out` and returns how many.
  int process(float x, Event* out) {
    // --- conditioning -------------------------------------------------
    float y = x - dcX_ + dcR_ * dcY_;
    dcX_ = x; dcY_ = y;
    y = lp2_.process(lp1_.process(y));
    ring_[w_ & kRingMask] = y;
    w_++;
    float a = fabsf(y);
    if (a > curMax_) curMax_ = a;
    if (++hopPos_ < kHop) return 0;
    hopPos_ = 0;
    return hop(out);
  }

  // --- accessors used by the multi-string manager / UI ----------------
  State   state() const      { return state_; }
  float   envelope() const   { return env_; }
  float   attackPeak() const { return peak_; }
  int     note() const       { return note_; }
  float   lastPitch() const  { return lastSemi_; }
  int     openNote() const   { return open_; }
  // Per-string threshold factor: effective trigger level = cfg.onThreshold * this.
  void    setThreshold(float t) { thr_ = t; }
  // Per-string note-off tuning (negative = use the shared TrackerConfig value).
  void    setOffRatio(float r)    { offK_ = r; }        // note off below threshold x this
  void    setLostTimeout(int smp) { lostK_ = smp; }     // note off after this many samples without pitch
  // Fixed velocity scale shared by all strings (level that maps to velocity 1).
  // 0 = old behaviour (velocity measured from this string's own threshold).
  void    setVelocityFloor(float f) { velFloor_ = f; }
  // Re-pluck test: how much of a volume rise the OTHER ringing strings could
  // cause by leaking into this coil (set every frame by BassTracker).
  void    setLeakAllowance(float a) { leakAllow_ = a; }
  float   threshold() const  { return cfg_->onThreshold * thr_; }
  // Kill the current note/attempt without emitting anything (crosstalk).
  void suppress() { state_ = IDLE; armed_ = false; note_ = -1; }
  // Not yet: stay in ATTACK and confirm again on the next hop (used while a
  // louder string hasn't found its pitch, so leakage can be compared with it).
  void defer() { state_ = ATTACK; note_ = -1; }
  // How well this string's recent signal repeats every T samples
  // (0 = perfectly, ~1 = not at all, 2 = not enough audio to tell).
  // sinceOnset: only look at audio since the current pluck started.
  float repeatsAt(float T, bool sinceOnset = false) {
    int N = (int)(3.0f * T) + 4;
    if (N > kMaxWin) N = kMaxWin;
    if (sinceOnset) {
      int avail = (int)(w_ - onsetW_) - cfg_->attackSkip;
      if (avail < (int)(2.0f * T) + 4) return 2.0f;
      if (N > avail) N = avail;
    }
    int Wc = N - (int)ceilf(T) - 3;
    if (Wc < (int)(0.75f * T)) return 2.0f;
    uint32_t start = w_ - (uint32_t)N;
    for (int i = 0; i < N; i++) win_[i] = ring_[(start + i) & kRingMask];
    float lag;
    return nsdMin(win_, N, Wc, T, &lag);
  }
  // Undo a rejected legato change: the string keeps sounding its old note.
  void keepNote(int n) { note_ = n; }

 private:
  static const int kEnvMax = 32;
  static int blocksFor(float periodSamples) {
    int b = (int)ceilf(1.1f * periodSamples / kHop) + 1;
    return b < 3 ? 3 : (b > kEnvMax ? kEnvMax : b);
  }

  // ------------------------------------------------------------------
  int hop(Event* out) {
    int n = 0;
    float bm = curMax_;
    curMax_ = 0;
    // envPrev = max of the previous (envBlocks_-1) blocks, env = incl. current
    float prev = 0;
    for (int i = 1; i < envBlocks_; i++) {
      float v = blockMax_[(bmIdx_ - i + kEnvMax) % kEnvMax];
      if (v > prev) prev = v;
    }
    blockMax_[bmIdx_] = bm;
    bmIdx_ = (bmIdx_ + 1) % kEnvMax;
    envPrev_ = prev;
    env_ = bm > prev ? bm : prev;

    const float onTh = threshold();
    const float offTh = onTh * (offK_ >= 0.0f ? offK_ : cfg_->offRatio);
    bool jump = bm > onTh && bm > cfg_->reattackRatio * prev;
    if (state_ == SOUNDING) {
      // Re-pluck test while a note rings: compare this block with the
      // blocks exactly one period earlier (same point in the waveform), so
      // asymmetric waveforms don't fake an amplitude jump and a re-pluck
      // shortly after a mute is still caught.
      int pb = (int)lroundf(period_ / kHop);
      float ref = 0;
      for (int k = pb - 1; k <= pb + 1; k++) {
        if (k < 1 || k >= kEnvMax) continue;
        float v = blockMax_[(bmIdx_ - 1 - k + 2 * kEnvMax) % kEnvMax];
        if (v > ref) ref = v;
      }
      jump = bm > onTh && bm > cfg_->reattackRatio * ref && age_ > 2 * period_;
      // A rise small enough to be leakage beating from louder strings in a
      // chord is not a re-pluck (those fake re-plucks gave octave errors).
      if (jump && bm - ref <= leakAllow_) jump = false;
    }

    switch (state_) {
      case IDLE:
        if (env_ < offTh) armed_ = true;
        if (bm > onTh && (armed_ || jump)) startAttack(bm);
        break;

      case ATTACK: {
        age_ += kHop;
        if (age_ <= 60 && bm > peak_) peak_ = bm;        // 12 ms velocity window
        if (env_ < offTh) { n += noteOff(out + n); state_ = IDLE; armed_ = true; break; }
        if (age_ > cfg_->attackTimeout) { n += noteOff(out + n); state_ = IDLE; armed_ = false; break; }
        int N = age_ - cfg_->attackSkip;
        if (N > kMaxWin) N = kMaxWin;
        if (N < 3 * tauMin_ + 4) break;
        float tau, aper;
        int r = detect(N, &tau, &aper);
        if (r == FOUND) {
          float semi = hzToMidi(kSampleRate / tau);
#ifdef BASSMIDI_DEBUG
          BASSMIDI_DEBUG(idx_, age_, N, semi, aper);
#endif
          // Clean estimates confirm quickly; murky ones (e.g. a fifth
          // leaking in from a neighbouring string) need more evidence.
          bool agree = haveCand_ && fabsf(semi - cand_) < 0.5f;
          agreeCount_ = agree ? agreeCount_ + 1 : 1;
          bool confirmed = (aper < cfg_->strongAper) ||
                           (aper < cfg_->yinThreshold && agree) ||
                           (aper < 0.25f && agreeCount_ >= 4);
          // An "octave lower" reading is never trusted on a short window or a
          // single frame: it must hold on the full window for 3 frames in a row.
          if (octDown_ && !(N >= winNeeded_ && agreeCount_ >= 3)) confirmed = false;
          // Right between two notes (e.g. F2 read as "40.6"): one frame could
          // round either way, which gave E2 then a LEGATO to F2 a moment
          // later. Wait until two frames round to the same note (max ~40 ms).
          {
            const float frac = fabsf(semi - (float)lroundf(semi));
            const bool sameNote = haveCand_ && lroundf(cand_) == lroundf(semi);
            if (confirmed && frac > 0.30f && !(sameNote && agreeCount_ >= 2) && age_ < 200)
              confirmed = false;
          }
          cand_ = semi; haveCand_ = true;
          if (confirmed) {
            int nn = (int)lroundf(semi);
            n += noteOff(out + n);        // end the note held through a re-pluck
            note_ = nn; state_ = SOUNDING; lostSamples_ = 0; changeCount_ = 0;
            envBlocks_ = blocksFor(tau); period_ = tau;
            medN_ = 0; pushMedian(semi); lastSemi_ = semi;
            vel_ = velocityFor(peak_);
            Event& e = out[n++];
            e.type = Event::NOTE_ON; e.string = (uint8_t)idx_; e.note = (uint8_t)nn;
            e.velocity = vel_; e.fresh = true;
          }
        }
        break;
      }

      case SOUNDING: {
        age_ += kHop;
        if (jump) {
          // Re-pluck (or a hard hammer-on): keep the old note sounding until
          // the new pitch is known, then swap - no silent gap.
          startAttack(bm);
          break;
        }
        if (env_ < offTh) {                           // decayed / muted
          n += noteOff(out + n);
          state_ = IDLE; armed_ = true;
          break;
        }
        // analyse every second hop (4 ms) to save CPU
        analyseToggle_ ^= 1;
        if (analyseToggle_) break;
        // Legato change in progress (quantized modes): analyse ONLY the audio
        // since the change was noticed, so the old pitch can't blend into a
        // bogus in-between note (e.g. a phantom fret 6 on a 5->7 hammer-on).
        if (inLegato_) {
          int Nl = (int)(w_ - legatoW_);
          if (Nl <= winNeeded_) {
            if (Nl < 3 * tauMin_ + 4) break;
            float tl, al;
            int rl = detect(Nl, &tl, &al);
            if (rl != FOUND) break;                    // wait for more audio
            float sl = hzToMidi(kSampleRate / tl);
            int rnl = (int)lroundf(sl);
            // Same note, or exactly an octave away: not a real change. A real
            // slide passes through the notes in between; a 12-semitone jump on
            // one string is a harmonic / leakage misread.
            // 11 and 13 count too: an octave read a semitone off (seen on
            // hardware: F2 on the A string -> LEGATO to E3).
            const int dl = rnl > note_ ? rnl - note_ : note_ - rnl;
            if (rnl == note_ || (dl >= 11 && dl <= 13) ||
                overtoneMisread(rnl, winNeeded_)) {
              inLegato_ = false; changeCount_ = 0; pendingNote_ = -1; break;
            }
            // fresh-audio window is clean: a very periodic frame, or two
            // agreeing frames, is enough
            bool ok = (al < cfg_->strongAper) || (confirmChange(rnl) || changeCount_ >= 2);
            if (ok) {
              inLegato_ = false;
              envBlocks_ = blocksFor(tl); period_ = tl; lastSemi_ = sl;
              n += retrigger(sl, out + n);
            }
            break;
          }
          inLegato_ = false;                           // took too long: normal tracking
        }
        int N = age_ - cfg_->attackSkip;
        if (N > winNeeded_) N = winNeeded_;
        float tau, aper;
        int r = detect(N, &tau, &aper);
        if (r != FOUND) {
          lostSamples_ += 2 * kHop;
          if (lostSamples_ > (lostK_ >= 0 ? lostK_ : cfg_->lostTimeout)) {
            n += noteOff(out + n);
            state_ = IDLE; armed_ = false;
          }
          break;
        }
        lostSamples_ = 0;
        float semi = pushMedian(hzToMidi(kSampleRate / tau));
        lastSemi_ = semi;
        float dev = semi - (float)note_;
        envBlocks_ = blocksFor(tau); period_ = tau;
        // Near the noise floor (decaying note) pitch is unreliable: hold it.
        // Tied to the trigger level, NOT the off level, so a low SUSTAIN
        // (e.g. 0.1) can't drop it into the noise. 0.5 x onTh keeps hammer-ons
        // working on soft plucks (1.5 x blocked them unless you plucked hard);
        // octave misreads are rejected separately below.
        const bool strong = env_ > 0.5f * onTh;
        const int  rn = (int)lroundf(semi);
        changeCount_ = 0; pendingNote_ = -1;
        const int  dOct = rn > note_ ? rn - note_ : note_ - rn;
        const bool octave = dOct >= 11 && dOct <= 13;   // octave, or one read a semitone off
        if (strong && fabsf(dev) > cfg_->changeSemis && rn != note_ && !octave &&
            !overtoneMisread(rn, winNeeded_)) {
          inLegato_ = true;                            // re-measure on fresh audio
          legatoW_ = w_ - 2 * kHop;
        }
        break;
      }
    }
    return n;
  }

  // Overtone check for legato changes. A string that is still vibrating at
  // the period of the note it is sounding has NOT changed note: the pitch
  // detector has just locked onto an overtone (e.g. A2 / A3 read on a
  // ringing open D2, whose 3rd harmonic is A3). A real fret change stops the
  // old period from repeating. Only used for jumps of 5+ semitones, which is
  // where overtone misreads land (+7, +19, +24 ...); small hammer-ons are
  // never blocked by it. The old note must also repeat BETTER than the new
  // one, so a string that really moved can always get back to the right note.
  bool overtoneMisread(int newNote, int N) {
    if (note_ < 0) return false;
    int d = newNote - note_; if (d < 0) d = -d;
    if (d < 5) return false;
    const float Told = kSampleRate / midiToHz((float)note_);
    const float Tnew = kSampleRate / midiToHz((float)newNote);
    const float Tmax = Told > Tnew ? Told : Tnew;
    if (N > kMaxWin) N = kMaxWin;
    int Wc = N - (int)ceilf(Tmax) - 3;
    if (Wc < (int)(0.75f * Told)) return false;       // not enough audio to judge
    uint32_t start = w_ - (uint32_t)N;
    for (int i = 0; i < N; i++) win_[i] = ring_[(start + i) & kRingMask];
    float lag;
    const float nOld = nsdMin(win_, N, Wc, Told, &lag);
    if (nOld >= 0.25f) return false;
    const float nNew = nsdMin(win_, N, Wc, Tnew, &lag);
    return nOld < nNew;
  }

  // A new note must be seen on `changeFrames` consecutive frames.
  bool confirmChange(int rn) {
    if (rn != pendingNote_) { pendingNote_ = rn; changeCount_ = 1; }
    else changeCount_++;
    return changeCount_ >= cfg_->changeFrames;
  }

  void startAttack(float bm) {
    state_ = ATTACK; age_ = 0; peak_ = bm; haveCand_ = false; armed_ = false; agreeCount_ = 0;
    envBlocks_ = envBlocksIdle_; inLegato_ = false;
    // Discard history so the analysis window starts at the pluck.
    onsetW_ = w_;
  }

  int noteOff(Event* out) {
    if (note_ < 0) return 0;
    out->type = Event::NOTE_OFF; out->string = (uint8_t)idx_;
    out->note = (uint8_t)note_; out->velocity = 0; out->fresh = false;
    note_ = -1;
    envBlocks_ = envBlocksIdle_; inLegato_ = false;
    return 1;
  }

  int retrigger(float semi, Event* out) {
    int n = noteOff(out);
    int nn = (int)lroundf(semi);
    note_ = nn; changeCount_ = 0; pendingNote_ = -1; medN_ = 0; pushMedian(semi);
    uint8_t v = velocityFor(env_);
    if (v > vel_) v = vel_;      // a legato note is never louder than the pluck
    Event& e = out[n++];
    e.type = Event::NOTE_ON; e.string = (uint8_t)idx_; e.note = (uint8_t)nn;
    e.velocity = v; e.fresh = false;
    return n;
  }

  uint8_t velocityFor(float amp) const {
    const float ref = velFloor_ > 0.0f ? velFloor_ : threshold();
    float db = 20.0f * log10f(amp / ref + 1e-9f);
    float v = 1.0f + 126.0f * db / cfg_->velRangeDb;
    return (uint8_t)clampv((int)lroundf(v), 1, 127);
  }

  float pushMedian(float s) {
    med_[medN_ % 3] = s; medN_++;
    if (medN_ < 3) return s;
    float a = med_[0], b = med_[1], c = med_[2];
    if (a > b) { float t = a; a = b; b = t; }
    if (b > c) { float t = b; b = c; c = t; }
    if (a > b) { float t = a; a = b; b = t; }
    return b;
  }

  // ------------------------------------------------------------------
  //  Pitch detection on the most recent N samples (since onset+skip).
  // ------------------------------------------------------------------
  enum { NONE_ = 0, PENDING = 1, FOUND = 2 };

  int detect(int N, float* tauOut, float* aperOut) {
    // copy last N samples, oldest first
    const float* x = win_;
    uint32_t start = w_ - (uint32_t)N;
    for (int i = 0; i < N; i++) win_[i] = ring_[(start + i) & kRingMask];

    octDown_ = false;
    int tmax = (int)(N * cfg_->kWin);
    const bool partial = tmax < tauMax_;
    if (!partial) tmax = tauMax_;
    if (tmax < tauMin_ + 2) return PENDING;
    int W = N - tmax;

    // YIN difference function + cumulative mean normalisation
    float running = 0;
    cmnd_[0] = 1.0f;
    for (int tau = 1; tau <= tmax; tau++) {
      float d = 0;
      const float* p = x;
      const float* q = x + tau;
      for (int j = 0; j < W; j++) { float t = p[j] - q[j]; d += t * t; }
      running += d;
      cmnd_[tau] = running > 0 ? d * tau / running : 1.0f;
    }

    int best = -1;
    for (int tau = tauMin_; tau <= tmax; tau++) {
      if (cmnd_[tau] < cfg_->yinThreshold) {
        while (tau + 1 <= tmax && cmnd_[tau + 1] < cmnd_[tau]) tau++;
        best = tau; break;
      }
    }
    if (best < 0) {
      float m = 1e9f;
      for (int tau = tauMin_; tau <= tmax; tau++)
        if (cmnd_[tau] < m) { m = cmnd_[tau]; best = tau; }
      if (m > cfg_->yinReject) return partial ? PENDING : NONE_;
    }
    if (best >= tmax - 1 && partial) return PENDING;   // still descending at edge
    float aper = cmnd_[best];

    // parabolic interpolation
    float tau = (float)best;
    if (best > 1 && best < tmax) {
      float s0 = cmnd_[best - 1], s1 = cmnd_[best], s2 = cmnd_[best + 1];
      float den = s0 - 2 * s1 + s2;
      if (fabsf(den) > 1e-9f) tau += clampv(0.5f * (s0 - s2) / den, -0.5f, 0.5f);
    }

    // Octave-down check: bridge-area sensors (piezo or a coil near the
    // saddles) often see a 2nd harmonic stronger than the fundamental.
    // If the signal is (much) more periodic at 2*tau, the real note is an
    // octave lower.  We need to be able to see 2*tau to decide.
    for (int iter = 0; iter < 2; iter++) {
      float t2 = 2.0f * tau;
      if (t2 > (float)tauMax_) break;
      int Wc = (int)tau;
      int room = N - (int)ceilf(t2) - 3;
      if (room < Wc) Wc = room;
      if (Wc < 4 || Wc < (int)(0.5f * tau)) return PENDING;
      float l2; float n2 = nsdMin(x, N, Wc, t2, &l2);
      float l1; float n1 = nsdMin(x, N, Wc, tau, &l1);
      // 18 Dec: was n1 > 0.10 && n2 < 0.4*n1. That moved real notes down an
      // octave (D3 at fret 12 -> D2) on clipping, hum or a little leakage.
      // Now the higher note must repeat clearly badly AND the lower one much
      // better. Weak-fundamental notes are still caught (tested down to 0.1x).
      if (n1 > 0.20f && n2 < 0.25f * n1) { tau = l2; aper = n2; octDown_ = true; }
      else break;
    }

    *tauOut = tau; *aperOut = aper;
    return FOUND;
  }

  // Normalised squared difference on the most recent Wc samples at lags
  // round(T)-2..round(T)+2; returns min value and (interpolated) best lag.
  float nsdMin(const float* x, int N, int Wc, float T, float* lagOut) {
    int c = (int)lroundf(T);
    float v[5]; float best = 1e9f; int bi = 2;
    for (int k = 0; k < 5; k++) {
      int L = c - 2 + k;
      v[k] = 2.0f;
      if (L < 1 || N - Wc - L < 0) continue;
      const float* a = x + (N - Wc - L);
      const float* b = x + (N - Wc);
      float num = 0, den = 1e-12f;
      for (int j = 0; j < Wc; j++) { float t = a[j] - b[j]; num += t * t; den += a[j] * a[j] + b[j] * b[j]; }
      v[k] = num / den;
      if (v[k] < best) { best = v[k]; bi = k; }
    }
    float lag = (float)(c - 2 + bi);
    if (bi > 0 && bi < 4) {
      float den = v[bi - 1] - 2 * v[bi] + v[bi + 1];
      if (fabsf(den) > 1e-9f) lag += clampv(0.5f * (v[bi - 1] - v[bi + 1]) / den, -0.5f, 0.5f);
    }
    *lagOut = lag;
    return best;
  }

  // ------------------------------------------------------------------
  const TrackerConfig* cfg_ = nullptr;
  int idx_ = 0, open_ = 0, tauMin_ = 2, tauMax_ = 100, envBlocks_ = 4, envBlocksIdle_ = 4, winNeeded_ = 200;
  int pendingNote_ = -1;
  bool inLegato_ = false;
  bool octDown_ = false;      // last detect() moved the pitch an octave down
  uint32_t legatoW_ = 0;
  Biquad lp1_, lp2_;
  float dcR_ = 0.985f, dcX_ = 0, dcY_ = 0;

  float ring_[kRing];
  uint32_t w_ = 0, onsetW_ = 0;
  int hopPos_ = 0;
  float curMax_ = 0, env_ = 0, envPrev_ = 0;
  float blockMax_[kEnvMax];
  int bmIdx_ = 0;

  State state_ = IDLE;
  bool armed_ = true, haveCand_ = false;
  int agreeCount_ = 0, age_ = 0, lostSamples_ = 0, changeCount_ = 0, analyseToggle_ = 0;
  int note_ = -1;
  uint8_t vel_ = 0;
  float period_ = 50, peak_ = 0, cand_ = 0, lastSemi_ = 0;
  float thr_ = 1.0f;          // per-string threshold factor (see setThreshold)
  float offK_ = -1.0f;        // per-string off ratio (-1 = cfg_->offRatio)
  int   lostK_ = -1;          // per-string lost-pitch timeout (-1 = cfg_->lostTimeout)
  float velFloor_ = 0.0f;     // shared velocity scale (0 = use threshold)
  float leakAllow_ = 0.0f;    // re-pluck rise that other strings' leakage can explain
  float med_[3]; int medN_ = 0;

  float win_[kMaxWin];
  float cmnd_[kMaxWin / 2 + 4];
};

// =====================================================================
//  BassTracker - owns one StringTracker per string and applies a
//  crosstalk gate (vibration from one string leaking into neighbours).
// =====================================================================
class BassTracker {
 public:
  float xtalkLevel = 0.30f;     // ignore a pluck smaller than this x loudest other string
  float xtalkSameNote = 0.60f;  // ...or than this, if it's the same note as that string
  float xtalkLegato   = 0.35f;  // legato change to another string's exact note: ignore below this
  float xtalkHarmonic = 0.45f;  // pluck at a louder string's harmonic (+12/+19/+24): ignore below this
  // Re-pluck while a note rings: the volume rise must be bigger than this x
  // the loudest OTHER string, or it's taken as leakage beating, not a pluck.
  float repluckXtalk  = 0.50f;

  void init(const int* openNotes, int numStrings, const TrackerConfig* cfg) {
    n_ = numStrings > kMaxStrings ? kMaxStrings : numStrings;
    for (int s = 0; s < n_; s++) t_[s].init(s, openNotes[s], cfg);
  }
  int numStrings() const { return n_; }
  StringTracker& string(int s) { return t_[s]; }

  // ---- Crosstalk cancellation -------------------------------------
  // Each sensor also hears its neighbours.  xt_[s][o] is how much of
  // sensor o's signal appears on sensor s; it is learned by plucking each
  // string alone (learnBegin/learnSample/learnEnd) and subtracted from
  // every incoming frame.
  float xt_[kMaxStrings][kMaxStrings] = {};

  void learnBegin(int src) {
    learnSrc_ = src;
    for (int s = 0; s < kMaxStrings; s++) { accXY_[s] = 0; }
    accXX_ = 0;
  }
  void learnSample(const float* x) {         // raw frame while only `src` rings
    if (learnSrc_ < 0) return;
    float xs = x[learnSrc_];
    accXX_ += (double)xs * xs;
    for (int s = 0; s < n_; s++) accXY_[s] += (double)x[s] * xs;
  }
  void learnEnd() {
    if (learnSrc_ >= 0 && accXX_ > 1e-6)
      for (int s = 0; s < n_; s++)
        if (s != learnSrc_) xt_[s][learnSrc_] = clampv((float)(accXY_[s] / accXX_), -0.6f, 0.6f);
    learnSrc_ = -1;
  }

  // Process one frame (one raw sample per string). Returns event count.
  int processFrame(const float* x, Event* out, int maxOut) {
    float c[kMaxStrings];
    for (int s = 0; s < n_; s++) {
      float v = x[s];
      for (int o = 0; o < n_; o++) if (o != s) v -= xt_[s][o] * x[o];
      c[s] = v;
    }
    // How much a louder string ringing elsewhere could pump this one.
    for (int s = 0; s < n_; s++) {
      float other = 0.0f;
      for (int o = 0; o < n_; o++)
        if (o != s && t_[o].envelope() > other) other = t_[o].envelope();
      t_[s].setLeakAllowance(repluckXtalk * other);
    }
    int n = 0;
    Event tmp[4];
    for (int s = 0; s < n_; s++) {
      int k = process(s, c[s], tmp);
      for (int i = 0; i < k && n < maxOut; i++) out[n++] = tmp[i];
    }
    return n;
  }

  // Process one sample for string s. Returns number of events in out (<=3).
  int process(int s, float x, Event* out) {
    int n = t_[s].process(x, out);
    int k = 0;
    for (int i = 0; i < n; i++) {
      Event& e = out[i];
      if (e.type == Event::NOTE_ON) {
        if (e.fresh) {
          if (isCrosstalk(s, e.note, t_[s].attackPeak())) { t_[s].suppress(); continue; }
          if (louderStringStillAttacking(s, t_[s].attackPeak())) { t_[s].defer(); continue; }
          if (quietAndUnclear(s, e.note)) { t_[s].defer(); continue; }
          noteDiagnostics(s, e.note);
        } else if (isLegatoCrosstalk(s, e.note)) {
          // Rejected legato change: don't kill the string (that used to
          // leave it silent). Drop the matching NOTE_OFF and keep the old note.
          if (k > 0 && out[k - 1].type == Event::NOTE_OFF && out[k - 1].string == e.string) {
            t_[s].keepNote(out[k - 1].note);
            k--;
          } else {
            t_[s].suppress();
          }
          continue;
        }
      }
      out[k++] = e;
    }
    return k;
  }

 private:
  // A legato pitch change on string s that just copies a louder note
  // ringing on another string is leakage, not playing.
  // Only an exact pitch (or octave) match counts, and only if this string
  // is much quieter: a real hammer-on is softer than the pluck, so the old
  // "within 1 semitone, < 60%" rule threw away many genuine ones.
  bool isLegatoCrosstalk(int s, int note) {
    float mine = t_[s].envelope();
    for (int o = 0; o < n_; o++) {
      if (o == s || t_[o].note() < 0) continue;
      if (!relatedNote(t_[o].note(), note)) continue;
      int d = t_[o].note() - note; if (d < 0) d = -d;
      if (mine < (d <= 1 ? xtalkLegato : xtalkHarmonic) * t_[o].envelope()) return true;
    }
    return false;
  }
  // Leakage arrives at the other string's pitch, but the neighbouring coil
  // often reads it a semitone off or an octave away (seen on real hardware:
  // D3 played -> A coil read D2; A2 played -> E coil A1, D coil Ab2).
  static bool relatedNote(int a, int b) {
    if (a < 0 || b < 0) return false;
    int d = a - b; if (d < 0) d = -d;
    return d <= 1 || harmonicOf(d);
  }
  // Semitone distances where a string's harmonics land (octave, octave +
  // fifth, two octaves), allowing the reading to be a semitone off.
  static bool harmonicOf(int d) {
    if (d < 0) d = -d;
    return (d >= 11 && d <= 13) || (d >= 18 && d <= 20) || (d >= 23 && d <= 25);
  }
  // A quiet pluck while a louder string sounds must repeat cleanly at its OWN
  // pitch before it counts. A real plucked note does within a few ms; smeared
  // leakage never does (seen on hardware: G2 on A -> D and E coils read
  // "Eb2" at 0.3-0.5x, repeating at only 0.31 / 0.32). Until then the pluck
  // waits; if it never gets clean it times out silently.
  bool quietAndUnclear(int s, int note) {
    const float mine = t_[s].attackPeak();
    bool quiet = false;
    for (int o = 0; o < n_; o++)
      if (o != s && t_[o].note() >= 0 && mine < xtalkSameNote * t_[o].envelope()) quiet = true;
    if (!quiet) return false;
    return t_[s].repeatsAt(kSampleRate / midiToHz((float)note), true) > clearPitch;
  }
 public:
  float clearPitch = 0.20f;     // see quietAndUnclear (0 = perfect repeat)
 private:
  // Record why an accepted pluck was NOT taken as leakage, for the 'n' printout.
  void noteDiagnostics(int s, int note) {
    Diag& g = diag[s];
    g.other = -1;
    float best = 0.0f;
    for (int o = 0; o < n_; o++)
      if (o != s && t_[o].note() >= 0 && t_[o].envelope() > best) { best = t_[o].envelope(); g.other = o; }
    if (g.other < 0) return;
    g.otherNote = t_[g.other].note();
    g.ratio  = t_[s].attackPeak() / best;
    g.rOther = t_[s].repeatsAt(kSampleRate / midiToHz((float)g.otherNote));
    g.rMine  = t_[s].repeatsAt(kSampleRate / midiToHz((float)note), true);
  }
 public:
  // Filled for every accepted pluck while another string is sounding:
  // other = that (loudest) string, -1 = none.
  struct Diag { int other = -1; int otherNote = 0; float ratio = 0, rOther = 0, rMine = 0; };
  Diag diag[kMaxStrings];
 private:
  // A much louder string that was just plucked but has no pitch yet: wait for
  // it, so a leaked copy of its note isn't confirmed first (seen on hardware:
  // D coil fired Ab2 a moment before the A string's own A2).
  bool louderStringStillAttacking(int s, float mine) {
    for (int o = 0; o < n_; o++)
      if (o != s && t_[o].state() == StringTracker::ATTACK &&
          mine < xtalkSameNote * t_[o].envelope()) return true;
    return false;
  }
  bool isCrosstalk(int s, int note, float mine) {
    for (int o = 0; o < n_; o++) {
      if (o == s) continue;
      float other = t_[o].envelope();
      if (mine < xtalkLevel * other) return true;
      if (mine >= xtalkSameNote * other || t_[o].note() < 0) continue;
      int d = t_[o].note() - note; if (d < 0) d = -d;
      if (d <= 1) return true;                        // same note (read a semitone off)
      // A coil next to a loud string hears mostly that string's 2nd and 4th
      // harmonics, hardly its fundamental (measured on this pickup: E coil
      // read A2 when open A was plucked, A and D coils read E3 from open E).
      // So a quieter note an octave, octave+fifth or two octaves ABOVE a
      // louder ringing string is its leakage.
      if (note > t_[o].note() && harmonicOf(note - t_[o].note()) && mine < xtalkHarmonic * other) return true;
      // An octave BELOW a louder string (seen on hardware: D3 -> A coil D2,
      // C3 -> A coil C2). A real octave shape has the low note as the root,
      // not 2x+ quieter than the top one, so this is leakage.
      if (note < t_[o].note() && d >= 11 && d <= 13) return true;
      // Leaked copy of the louder string, read as another note (seen on
      // hardware: D3 played -> A coil read D2; open A1 -> muted E coil read
      // F2 from A's 3rd harmonic). A leaked copy repeats at the LOUD string's
      // period whatever note it was read as; a real second note doesn't.
      const float Tother = kSampleRate / midiToHz((float)t_[o].note());
      const float rOther = t_[s].repeatsAt(Tother);
      if (rOther >= 0.25f) continue;
      // Read LOWER than the louder string: a real lower note can't repeat at
      // the higher note's period, so repeating there means leakage.
      if (note < t_[o].note()) return true;
      // Read HIGHER: a real octave above (or other overtone-shaped note)
      // repeats at the louder string's period too, so it only counts as
      // leakage if it repeats there clearly better than at its own pitch.
      const float Tmine = kSampleRate / midiToHz((float)note);
      if (rOther + 0.03f < t_[s].repeatsAt(Tmine)) return true;
    }
    return false;
  }
  StringTracker t_[kMaxStrings];
  int n_ = 0;
  int learnSrc_ = -1;
  double accXY_[kMaxStrings] = {}, accXX_ = 0;
};

}  // namespace bassmidi
