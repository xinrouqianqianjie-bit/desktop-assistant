# 桌面助手 - 手机 APP（只打包手机端，不含服务端）

手机 APP（Python + Flet），四个功能：收发数据、传文件、远程控制电脑、显示桌面。
这个包只打手机 APP，服务端不打包、不包含在内，服务端另外单独跑。

## 项目结构

```
.
├── src/
│   ├── main.py          # 手机 APP 入口，Flet 0.28.3，ft.app(target=main)
│   └── assets/
│       └── icon.png     # 自定义 APP 图标，1024x1024，换这张图就换图标
├── pyproject.toml       # 打包配置，flet==0.28.3 已锁定
├── .github/workflows/build-apk.yml  # GitHub Actions 自动打包 APK
└── BUILD_APK.md         # 本地打包详细教程
```

## 方法一：GitHub 上打包（推荐，不用装 Flutter / Android SDK）

### 第 1 步：建仓库并上传
1. 打开 github.com，右上角 `+` → `New repository`
2. Repository name 填 `desktop-assistant`，选 Public（免费账号的 Actions 额度够用，Private 也行）
3. 不要勾选 Add README / .gitignore，建一个空仓库
4. 把这个 zip 解压后，**把里面的所有文件和文件夹**（`src/`、`pyproject.toml`、`.github/`、`README.md`）上传到仓库根目录
   - 网页上传：仓库页面点 `Add file` → `Upload files`，把文件拖进去，点 `Commit changes`
   - 注意：`.github` 是隐藏文件夹，网页上传时要确认它也传上去了；如果看不到，用 git 命令行推：
     ```bash
     git init
     git add .
     git commit -m "Desktop Assistant v1"
     git branch -M main
     git remote add origin https://github.com/你的用户名/desktop-assistant.git
     git push -u origin main
     ```

### 第 2 步：等自动打包
1. 推完代码后，点仓库顶部的 `Actions` 标签
2. 会看到 `Build APK` 正在跑，第一次大概 10-20 分钟（GitHub 在云端下载 Flutter + Android SDK）
3. 跑完变绿勾，点进去那次运行
4. 拉到最下面 `Artifacts`，下载 `desktop-assistant-apk`
5. 解压后得到 `app-release.apk`，发到手机上安装

### 第 3 步：手动再打一次（改完代码后）
- 改完 `src/main.py` 后推一次代码，就会自动再打一次
- 或者不推代码，在 `Actions` → `Build APK` → 右上角 `Run workflow` 手动触发

### 打包失败怎么办？
点那次失败的运行，看红色那一步的日志，最常见的是：
- `module 'flet' has no attribute 'app'`：pyproject.toml 里 flet 版本被改成了 1.x，改回 `flet==0.28.3`
- 网络超时：点 `Re-run jobs` 再跑一次
- 图标问题：确认 `src/assets/icon.png` 存在，是 PNG，1024x1024

## 方法二：本地打包
见 `BUILD_APK.md`，Windows 上跑 `flet build apk`，第一次也要下载 Flutter + Android SDK。

## 自定义 APP 图标

图标就是 `src/assets/icon.png`，1024x1024 的 PNG。
Flet 打包时会自动用它生成各尺寸的图标和启动画面。

换图标三步：
1. 准备一张 1024x1024 的 PNG，最好是圆角方形、底色纯色、中间一个简单白色图案，
   小尺寸下也能看清（不要放小字）
2. 替换 `src/assets/icon.png`，文件名必须 exactly 是 `icon.png`
3. 重新推代码到 GitHub（或本地重新 `flet build apk`），新 APK 的图标就变了

想换名字：改 `pyproject.toml` 里 `[tool.flet] product = "桌面助手"`，
想换包名：改 `org = "com.gxfs"`，改完重新打包。

## 怎么用

1. 电脑上另外跑服务端（服务端不在这个包里，你之前那份 `server.py` 照常跑），
   记下打印的局域网 IP，比如 `192.168.1.100:8000`
2. 手机和电脑连同一个 Wi-Fi
3. 打开 APP，填 IP，点连接，切 Tab 用：消息 / 文件 / 控制 / 桌面

## 安全提醒
远程控制能动鼠标键盘，传文件能写硬盘，只在自己局域网用，不要直接暴露到公网。
