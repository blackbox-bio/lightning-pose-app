/** L = Labeler */
export interface LKeypoint {
  x: number;
  y: number;
  keypointName: string;
  /** Placed by multiview projection and not yet checked by the labeler.
   * Shown hollow; Save writes it as empty until it is confirmed. */
  unconfirmed?: boolean;
}

/** The same keypoint without the unconfirmed flag. */
export function confirmedKp(kp: LKeypoint): LKeypoint {
  if (!kp.unconfirmed) return kp;
  const rest = { ...kp };
  delete rest.unconfirmed;
  return rest;
}

export class LKPUtils {
  constructor(public kp: LKeypoint) {}
  isNaN() {
    return isNaN(this.kp.x) || isNaN(this.kp.y);
  }
}

export function lkp(kp: LKeypoint) {
  return new LKPUtils(kp);
}
