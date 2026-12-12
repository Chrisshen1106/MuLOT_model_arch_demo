export const figureZh = {
  title: 'MuLOT 模型架構', intro: '沿著流動的點看簽名如何通過模型。點選圖中的模組查看細節。',
  paper: '論文 Fig. 1 · MuLOT 整體架構', pauseMotion: '暫停流動點', resumeMotion: '恢復流動點',
  panHint: '左右滑動查看架構圖', panLeft: '向左移動架構圖', panRight: '向右移動架構圖',
  location: '架構位置', classifiers: '分類損失',
  gaussianPlot: '標準常態曲線與本次裁切後的抽樣位置',
  names: { split: 'HanSig 資料與抽樣', affine: '雙視圖仿射', encoder: '卷積編碼器', fusion: '特徵融合', grca: 'GRCA',
    vicreg: 'VICReg', cotuplet: 'Co-tuplet', gaussian: '高斯負例', name: '姓名損失', writer: '書寫者損失', local: 'Local OT',
    update: '反向傳播', match: '驗證推論', enrollment: '參考簽名', decision: '驗證判定' },
}
export const figureEn = {
  title: 'MuLOT architecture', intro: 'Follow the moving dots through the model. Select a block in the diagram to see how it works.',
  paper: 'Paper Fig. 1 · MuLOT architecture', pauseMotion: 'Pause moving dots', resumeMotion: 'Resume moving dots',
  panHint: 'Swipe to explore the architecture', panLeft: 'Scroll left', panRight: 'Scroll right',
  location: 'In the architecture', classifiers: 'Classification losses',
  gaussianPlot: 'Standard normal curve and the clipped draw',
  names: { split: 'HanSig dataset and sampling', affine: 'Affine views', encoder: 'Convolutional encoder', fusion: 'Feature fusion', grca: 'GRCA',
    vicreg: 'VICReg', cotuplet: 'Co-tuplet', gaussian: 'Gaussian negatives', name: 'Name loss', writer: 'Writer loss', local: 'Local OT',
    update: 'Backpropagation', match: 'Verification', enrollment: 'Enrollment', decision: 'Decision' },
}
