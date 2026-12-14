// Capture on the grid so a drag can cross cells or briefly leave its bounds.
export function gridCellAtPointer(event, columns = 8, rows = 4) {
  const grid = event.currentTarget
  if (event.type === 'pointerdown') {
    if (!event.isPrimary || event.button !== 0) return -1
    grid.setPointerCapture(event.pointerId)
  } else if (!grid.hasPointerCapture(event.pointerId) || !(event.buttons & 1)) return -1

  const rect = grid.getBoundingClientRect()
  const col = Math.max(0, Math.min(columns - 1, Math.floor((event.clientX - rect.left) * columns / rect.width)))
  const row = Math.max(0, Math.min(rows - 1, Math.floor((event.clientY - rect.top) * rows / rect.height)))
  return row * columns + col
}
