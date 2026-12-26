/** One family for every sign on the screen: dark glass, white picture and word, a thin warm edge. What is due now has a brighter edge and a soft glow. */
export const GLASS = 'rgba(16,17,20,.62)', EDGE = 'rgba(255,222,172,.6)', WARM = '#ffe6bd',
  /** a button at rest */ REST = `background:${GLASS};color:#fff;box-shadow:inset 0 0 0 1.5px ${EDGE},0 3px 16px rgba(0,0,0,.42);text-shadow:0 1px 3px rgba(0,0,0,.6);`,
  /** a button that is due now */ DUE = `background:rgba(16,17,20,.7);color:#fff;box-shadow:inset 0 0 0 3.5px ${WARM},0 0 0 1.5px rgba(16,17,20,.55),0 0 30px 6px rgba(255,196,110,.5);`;
