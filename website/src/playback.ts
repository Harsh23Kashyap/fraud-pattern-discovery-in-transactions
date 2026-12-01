// Finite, user-started playback that pauses on hidden tabs and is skipped under reduced motion.
export const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

export type PlayState = "playing" | "paused" | "done";

export class Playback {
  private timer: number | undefined;
  private step = 0;
  private readonly onHidden = (): void => { if (document.hidden) this.pause(); };
  constructor(private steps: number, private intervalMs: number, private onStep: (i: number) => void, private onState: (s: PlayState) => void) {
    document.addEventListener("visibilitychange", this.onHidden);
  }
  get position(): number { return this.step; }
  get playing(): boolean { return this.timer !== undefined; }
  play(): void {
    if (reducedMotion.matches) { this.jump(this.steps - 1); return; }
    if (this.timer !== undefined) return;
    if (this.step >= this.steps - 1) this.jump(0);
    this.onState("playing");
    this.timer = window.setInterval(() => {
      if (this.step >= this.steps - 1) { this.stop("done"); return; }
      this.jump(this.step + 1);
    }, this.intervalMs);
  }
  pause(): void { if (this.timer !== undefined) this.stop("paused"); }
  reset(): void { this.pause(); this.jump(0); }
  jump(i: number): void { this.step = Math.max(0, Math.min(i, this.steps - 1)); this.onStep(this.step); }
  dispose(): void { window.clearInterval(this.timer); this.timer = undefined; document.removeEventListener("visibilitychange", this.onHidden); }
  private stop(state: "paused" | "done"): void { window.clearInterval(this.timer); this.timer = undefined; this.onState(state); }
}
