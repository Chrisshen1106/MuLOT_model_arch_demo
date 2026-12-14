# MuLOT Studio

首頁以作者版論文 Fig. 1 為入口。點選方塊可查看 HanSig 的真跡、仿簽與書寫者切分，對照仿射視圖，或用五個實測投影維度探索 VICReg。變異頁取訓練批次中三位書寫者的三個不同姓名，分別顯示三張示例的標準差與整批 48 張的變異損失。一致性與共變異頁使用三張同名真跡。點選 Local OT 可查看 Conv3 特徵如何轉成局部描述子，以及墨跡權重如何參與配對。

## 下載並啟動前端

操作展示只需啟動前端，運算紀錄已隨專案附上。已經 clone 的話，直接進入專案的 `frontend` 目錄。

```sh
git clone https://github.com/Chrisshen1106/MuLOT_model_arch_demo.git
cd MuLOT_model_arch_demo/frontend
```

### 在 hyper90 上啟動

這台主機的 Node.js 和 npm 裝在 `/home/chrisshen8/OSV_Demo_Site/.runtime`，直接使用下面的路徑。新 clone 要先在 `frontend` 安裝依賴。

```sh
mulot_runtime=/home/chrisshen8/OSV_Demo_Site/.runtime
PATH="$mulot_runtime/node/bin:$PATH" "$mulot_runtime/node/bin/node" "$mulot_runtime/npm/bin/npm-cli.js" ci
```

依賴已經安裝後，每次在 `frontend` 執行這行即可啟動。

```sh
/home/chrisshen8/OSV_Demo_Site/.runtime/node/bin/node ./node_modules/.bin/vite --host 127.0.0.1 --port 5173 --strictPort
```

### 在其他電腦上啟動

在已安裝 Node.js 22.12 以上及 npm 的電腦上，進入 `frontend` 執行。

```sh
npm ci
npm run dev -- --port 5173 --strictPort
```

保持終端機開啟，在瀏覽器開啟 [http://127.0.0.1:5173](http://127.0.0.1:5173)。如果使用 VS Code Remote SSH，在 **Ports** 面板轉發遠端的 `5173`，再開啟面板顯示的本機網址。

## 關閉前端

用完後回到啟動前端的終端機，按 **Ctrl+C** 停掉 Vite 並釋放 `5173`。若有在 VS Code 轉發，也可以在 **Ports** 面板移除該 port。下次開啟時，在 `frontend` 目錄重新執行啟動指令即可。

## 運算紀錄與簽名圖片

`frontend/public/trace.json` 含 HanSig 批次分組、4×8 墨跡摘要、張量形狀、通道權重、損失、梯度、參數更新量、成本矩陣和傳輸矩陣。公開頁面直接播放這份紀錄，使用 Vue 3、Vue I18n、KaTeX 和 Canvas，部署不需模型權重或 Python 伺服器。

`scripts/record_trace.py` 使用 `Thesis/experiment/MFF_local_ot/train.py` 與 `components.py` 實際執行 MuLOT。訓練以 seed 26 的 epoch 20 checkpoint 為起點，抽一個 epoch 21 的批次，載入既有 AdamW 狀態與高斯特徵記憶，完成一次前向、反傳和權重更新。更新前後各量測一次同一張保留測試組真跡的特徵。其餘前向示例與 Local OT 配對使用 epoch 70 的 EMA。驗證使用凍結的訓練尺度，將一張真跡和一張熟練仿簽各配對十張參考。門檻是可調整的教學示例。

工作機上可用原有的 Thesis Python 環境重新錄製。`--device cpu` 可改用 CPU。

```sh
/home/chrisshen8/Thesis/.venv/bin/python scripts/record_trace.py --thesis /home/chrisshen8/Thesis
```

本機與 GitHub Pages 共用 `data/local/signatures/index.json` 及同目錄的 165 張 HanSig PNG，包含 48 張批次簽名、96 張仿射視圖、9 張示範圖片、10 張參考簽名和 2 張查詢簽名。建置會核對清單、紀錄編號與圖片尺寸，將對應檔案輸出到 `frontend/dist/signatures/`。缺少檔案或紀錄不符時會中止建置。舊的 `data/signatures/*.webp` 合成圖不再載入。

若重新錄製，從專案根目錄執行 `python3 scripts/prepare_local_signatures.py`，可由 `frontend/.local/hansig-images.json` 匯出展示所需的 PNG 和清單。原始資料包、掃描圖和其他本機資料仍由 Git 忽略。

### Local OT 配對動畫

點選 Fig. 1 的 Local OT，可在簽名、每格平均墨跡與正規化質量之間切換。正規化質量顯示原圖各格的墨跡權重，留白越多，權重越小。點選或拖動簽名格子、4 × 8 特徵格或 32 × 32 矩陣可改變配對。播放時依序顯示 Sinkhorn 第 1、2、5、10、20 輪的傳輸量與局部距離。

每個訓練批次包含 48 張簽名的 96 個視圖。矩陣旁的特徵圖按高 × 寬 × 通道標示單張視圖的尺寸。Conv3 的 F₃ 為 34 × 51 × 384，顏色表示各位置的通道均方根。局部投影與自適應平均池化產生 4 × 8 × 64 的特徵。每格 64 維向量經 L2 正規化後，配對成本為 1 減去兩向量的餘弦相似度，再加上位置成本。Sinkhorn 使用全部成本及兩張圖的墨跡權重分配傳輸量。

重新錄製並匯出 PNG 後，在專案根目錄執行下列指令更新 `frontend/src/assets/local-features.json`。使用和原紀錄相同的裝置與 epoch 70 EMA 權重，以相同順序載入十張參考和兩張查詢。腳本會先核對已錄製的描述子維度、墨跡權重與兩組完整成本矩陣，僅匯出示範用的三張簽名特徵。若紀錄編號不符，前端保留原圖、權重及矩陣檢視，隱藏額外的特徵明細。

```sh
/home/chrisshen8/Thesis/.venv/bin/python scripts/record_local_features.py --thesis /home/chrisshen8/Thesis
```

### 卷積掃描

點選 Fig. 1 的卷積編碼器可切換八個卷積層。每層都從左上角開始，由左至右逐列往下掃描，到右下角自動停止。再按播放即可從頭開始。點輸入圖或輸出圖可暫停，再用前後鍵逐格觀察。上方尺寸按高 × 寬排列，右圖顯示一個 filter 在 ReLU、BN 和池化前的卷積值。下方可展開整層輸出的全通道均方根和原圖感受野。

重新錄製並匯出 PNG 後，在專案根目錄執行下列指令更新 `frontend/src/assets/convolutions.json`。腳本會用同一份 EMA 權重和第一張保留簽名的視圖 A，核對每層輸出的均方根，再選取空間變化明顯的通道。多通道卷積只放大其中一個輸入通道及其權重，輸出值仍來自所有通道。若紀錄編號不同，前端只顯示感受野對照。

```sh
/home/chrisshen8/Thesis/.venv/bin/python scripts/record_convolutions.py --thesis /home/chrisshen8/Thesis
```

## GitHub Pages

**公開前請確認授權。** [HanSig 資料使用協議第 3 條](https://github.com/hsinmin/HanSig/blob/main/Agreement) 限制再發布資料集的任何部分。GitHub 和 Pages 訪客可以下載展示用 PNG。只有在取得涵蓋這些圖片的公開發布授權後，才能把它們提交到公開儲存庫或部署到公開網站。

已取得授權時，可在專案根目錄檢查待提交的檔案。這次需要包含 `data/local/signatures/` 中的 PNG 和清單。推送到 `main` 會觸發 Pages 建置。

```sh
cd /home/chrisshen8/MuLOT_model_arch_demo
git status --short --untracked-files=all
git add --dry-run .gitignore README.md frontend scripts data/local/signatures
```

在 GitHub repo 的 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。若首次部署失敗，完成這項設定後可到 **Actions → Deploy MuLOT Studio to GitHub Pages → Run workflow**，選 `main` 重跑。部署成功後，**Settings → Pages** 會顯示網站網址，後續推送到 `main` 會自動更新。 [部署來源](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [自訂工作流程](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
