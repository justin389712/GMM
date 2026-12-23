# 方案 A：GitHub Pages + GitHub Actions（iPhone 桌面 PWA 部署指南）

特点：**完全免费、零服务器维护、打开秒加载、自动每小时更新**，且自动保存历史缓存支持手机端历史日期回放。

## 部署步骤（约 3 分钟）
1. **新建 GitHub 仓库**：登录 GitHub，新建一个仓库（如 `global-markets-monitor`，GitHub 免费版选 **Public** 即可启用 GitHub Pages；若有 GitHub Pro 可选 Private）。
2. **上传本压缩包全部文件**到仓库根目录（包含隐藏文件夹 `.github/workflows/refresh_markets.yml`、`index.html`、`manifest.json`、`icon-192.png`、`icon-512.png`、`update_market_data.py`）。
3. **配置 FRED API Key**：
   - 进入仓库 `Settings` → `Secrets and variables` → `Actions` → `New repository secret`
   - Name 填 `FRED_API_KEY`，Value 填你的 FRED API Key。
4. **开启 GitHub Pages 并运行首次刷新**：
   - 进入仓库 `Settings` → `Pages` → Source 选 `Deploy from a branch`，Branch 选 `main` / `/ (root)` → Save。
   - 进入仓库 `Actions` → 点击 `Refresh Global Markets Monitor` → 点击右侧 `Run workflow` 测试首次云端刷新（约 20–30 秒完成，之后工作日每小时自动运行）。
5. **安装到 iPhone 桌面**：
   - 用 iPhone **Safari** 打开 `https://<你的用户名>.github.io/<仓库名>/`
   - 点击底部中间的 **分享按钮** → 选择 **「添加到主屏幕」** → 完成！以后直接点桌面图标即可全屏秒开。
