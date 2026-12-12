// The deep branch covers the full receptive field of the fused output.
export const deepBranch = { start: 12.5, stride: 8, field: 57 }

export function inputField(cell, layer, conv1Shape) {
  function extent(index, count, size) {
    const center = layer.start + index * layer.stride
    // Conv1 and its unpadded pool see 13 pixels every two pixels. The
    // trailing partial window is dropped, even if a later layer uses padding.
    const limit = 13 + (count - 1) * 2
    const first = Math.max(0, center - layer.field / 2)
    const pixels = Math.min(limit, center + layer.field / 2) - first
    return { offset: first * 100 / size + '%', length: pixels * 100 / size + '%', pixels }
  }
  const x = extent(cell.x, conv1Shape[3], 220)
  const y = extent(cell.y, conv1Shape[2], 150)
  return {
    width: x.pixels, height: y.pixels,
    style: { left: x.offset, top: y.offset, width: x.length, height: y.length },
  }
}
