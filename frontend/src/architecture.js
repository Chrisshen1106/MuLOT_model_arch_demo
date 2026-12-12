export const figure = {
  source: import.meta.env.BASE_URL + 'mulot-figure-1.webp',
  width: 1774,
  height: 1052,
  viewBox: '0 0 1774 1052',
  encoderFrame: { x: 168, y: 17.5, width: 1119, height: 562.5, rx: 8 },
  inputWire: 'M146 372.5H210',
}

// Trace the centre of each printed border in the original 1774 × 1052 artwork.
// The hover target, keyboard outline and locator mask all use this same path.
function box(left, top, right, bottom, radius = 7, lowerRadius = radius) {
  const r = radius, b = lowerRadius
  return `M${left + r} ${top}H${right - r}Q${right} ${top} ${right} ${top + r}
    V${bottom - b}Q${right} ${bottom} ${right - b} ${bottom}
    H${left + b}Q${left} ${bottom} ${left} ${bottom - b}
    V${top + r}Q${left} ${top} ${left + r} ${top}Z`
}

const objective = (top, bottom, upper = 6, lower = 6) => box(1413.3, top, 1748.3, bottom, upper, lower)
const gaussianDivider = 342

// The two coloured bands meet only at the shared gate. Follow both Conv5
// blocks out to the left so the outline never cuts through their labels.
const branches = `
  M687 100.4H1263.6Q1271.6 100.4 1271.6 108.4
  V305.7Q1271.6 313.7 1263.6 313.7H1022.9V328.1
  H1263.6Q1271.6 328.1 1271.6 336.1V554.2Q1271.6 562.2 1263.6 562.2
  H687Q678.8 562.2 678.8 554.2V513.1H613Q608.7 513.1 608.7 509
  V443.5Q608.7 439.3 613 439.3H678.8V336.1Q678.8 328.1 687 328.1
  H803.7V313.7H687Q678.8 313.7 678.8 305.7V264.7H613Q608.7 264.7 608.7 260.5
  V195Q608.7 190.8 613 190.8H678.8V108.4Q678.8 100.4 687 100.4Z`

export const hotspots = [
  { id: 'split', path: box(3, 290, 152, 526) },
  // F1 starts higher than F2–F4. Leave the fusion inputs and S above the backbone.
  { id: 'encoder', path: `M213 166H281Q289 166 289 174V179Q289 187 297 187
    H562Q570 187 570 195V525Q570 533 562 533H213Q205 533 205 525V174Q205 166 213 166Z` },
  { id: 'fusion', path: `M310 57H611Q619 57 619 65V87Q619 95 627 95H643Q651 95 651 103
    V169Q651 177 643 177H310Q302 177 302 169V65Q302 57 310 57Z` },
  { id: 'grca', path: branches },
  { id: 'vicreg', path: objective(109.7, 207) },
  { id: 'cotuplet', path: objective(278.2, gaussianDivider, 6, 0) },
  { id: 'gaussian', path: objective(gaussianDivider, 375.8, 0, 6) },
  { id: 'name', path: objective(446.8, 544.2) },
  { id: 'writer', path: objective(615.2, 712.8) },
  { id: 'local', path: box(168, 618.1, 1287, 1015.7, 8) + objective(783.8, 881.2) },
  { id: 'update', path: box(1341.4, 17.5, 1760.6, 84.8, 8, 0) },
]

