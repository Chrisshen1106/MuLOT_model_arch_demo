# MuLOT Studio

首頁以作者版論文 Fig. 1 為入口。點選方塊可查看 HanSig 的真跡、仿簽與書寫者切分，對照仿射視圖，或用三張同名真跡的五個實測投影維度計算 VICReg。Local OT 的外框涵蓋墨跡權重、格點配對和局部距離。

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

本機開發伺服器會優先顯示 `data/local/signatures/` 裡與當前紀錄配對的真實 HanSig 圖片。若重新錄製，從專案根目錄執行 `python3 scripts/prepare_local_signatures.py`，可由 `frontend/.local/hansig-images.json` 匯出本機圖檔。這兩個位置都由 Git 忽略。 [HanSig 資料使用協議](https://github.com/hsinmin/HanSig/blob/main/Agreement)

供 GitHub Pages 使用的合成簽名圖放在根目錄的 `data/signatures/`，包含 96 張仿射視圖和其餘展示樣本。和程式一起提交後，Vite 會把圖片打包成相對路徑。需要重建示意圖時，可用有安裝 Pillow 的 Python 執行 `scripts/make_demo_signatures.py`。

## GitHub Pages

從現有 GitHub repo clone 後，在專案根目錄提交程式和簽名圖，再推到 `main`。

```sh
cd /home/chrisshen8/MuLOT_model_arch_demo
git add .gitignore README.md frontend scripts data/signatures
git status --short
git commit -m "Update MuLOT interactive demo"
git push origin main
```

在 GitHub repo 的 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。若首次部署失敗，完成這項設定後可到 **Actions → Deploy MuLOT Studio to GitHub Pages → Run workflow**，選 `main` 重跑。部署成功後，**Settings → Pages** 會顯示網站網址，後續推送到 `main` 會自動更新。 [部署來源](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [自訂工作流程](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
