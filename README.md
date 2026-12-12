# MuLOT Studio

首頁以作者版論文 Fig. 1 為入口。點選方塊可查看 HanSig 的真跡、仿簽與書寫者切分，對照仿射視圖，或用三張同名真跡的五個實測投影維度計算 VICReg。Local OT 的外框涵蓋墨跡權重、格點配對和局部距離。

## 在本機開啟

需要 Node.js 22.12 以上。

```sh
cd frontend
npm ci
npm run dev
```

開啟 Vite 顯示的網址即可。切換語言後，操作介面和解說會一起切換。每個細節視窗下方的「數學公式與實作細節」可以展開。

目前工作機的 Node.js 和 npm 不在預設 PATH。在 `frontend` 裡可用已安裝的 Node 直接啟動。

```sh
export PATH="/home/chrisshen8/OSV_Demo_Site/.runtime/node/bin:$PATH"
node /home/chrisshen8/OSV_Demo_Site/.runtime/npm/bin/npm-cli.js run dev
```

## 運算紀錄與原圖

`frontend/public/trace.json` 含 HanSig 批次分組、4×8 墨跡摘要、張量形狀、通道權重、損失、梯度、參數更新量、成本矩陣和傳輸矩陣。公開頁面直接播放這份紀錄，使用 Vue 3、Vue I18n、KaTeX 和 Canvas，部署不需模型權重或 Python 伺服器。

`scripts/record_trace.py` 使用 `Thesis/experiment/MFF_local_ot/train.py` 與 `components.py` 實際執行 MuLOT。訓練以 seed 26 的 epoch 20 checkpoint 為起點，抽一個 epoch 21 的批次，載入既有 AdamW 狀態與高斯特徵記憶，完成一次前向、反傳和權重更新。更新前後各量測一次同一張保留測試組真跡的特徵。其餘前向示例與 Local OT 配對使用 epoch 70 的 EMA。驗證使用凍結的訓練尺度，將一張真跡和一張熟練仿簽各配對十張參考。門檻是可調整的教學示例。

工作機上可用原有的 Thesis Python 環境重新錄製。`--device cpu` 可改用 CPU。

```sh
/home/chrisshen8/Thesis/.venv/bin/python scripts/record_trace.py --thesis /home/chrisshen8/Thesis
```

錄製也會在 git 忽略的 `frontend/.local/hansig-images.json` 產生原圖圖包。`npm run dev` 和 `npm run preview` 都會自動讀取這份圖包。GitHub Pages 會顯示格點摘要，可在 HanSig、仿射視圖、卷積編碼器、特徵融合或 VICReg 的視窗選「載入本機簽名圖包」，選擇與運算紀錄配對的檔案。匯入的圖包由瀏覽器本機讀取，在同一分頁重新整理後也可以繼續使用。原圖依 [HanSig 資料使用協議](https://github.com/hsinmin/HanSig/blob/main/Agreement) 管理。

## GitHub Pages

在 GitHub 建立空白的公開 repo，例如 `MuLOT_demo`，然後將本專案根目錄推到 `main`。

```sh
cd /home/chrisshen8/MuLOT_demo
git init -b main
git add .
git status --short
git commit -m "Add MuLOT interactive demo"
git remote add origin https://github.com/YOUR_USERNAME/MuLOT_demo.git
git push -u origin main
```

將 `YOUR_USERNAME` 換成 GitHub 帳號。若已建立本機 repo 或設定好 `origin`，略過對應步驟。原圖圖包位於 Git 忽略的 `frontend/.local/`。

推送後，在 GitHub repo 的 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。若 Actions 首次推送的任務已失敗，先完成 Pages 設定，再到 **Actions → Deploy MuLOT Studio to GitHub Pages → Run workflow**，選 `main` 執行。部署成功後，**Settings → Pages** 會顯示網址。專案網站的預設網址是 `https://YOUR_USERNAME.github.io/MuLOT_demo/`，後續推送到 `main` 會自動更新。[部署來源](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [自訂工作流程](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
