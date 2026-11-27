# 打包成手机 APP（Android APK）详细教程

目标：把 `mobile/main.py` 打成一个真正的安卓 APP，装到手机上，
不用电脑也能打开，手机和电脑连同一个 Wi-Fi 就能用。

全程在 Windows 上做，不需要 Mac。iPhone 要另外看文末。

## 0. 先想清楚：你要打哪种包？

| 包 | 命令 | 用途 |
|---|---|---|
| APK | `flet build apk` | 直接发给手机安装，最常用，先打这个 |
| AAB | `flet build aab` | 上 Google Play 商店用的，个人自用不用打 |
| Windows exe | `flet build windows` | 把手机 APP 顺便打成 Windows 桌面程序 |
| 网页版 | `flet build web` | 打成网页，手机浏览器打开就能用，不用安装 |

下面只讲 APK，其他大同小异。

## 1. 准备工作（只做一次）

### 1.1 电脑配置
- Windows 10 / 11，64 位
- 空闲磁盘至少 10 GB（Flutter + Android SDK + 打包缓存）
- 网络要能访问 Google / GitHub，第一次下载比较大，耐心等

### 1.2 Python 和 Flet 版本（关键，别装错）
我们的 `main.py` 是按 Flet 0.28 写的，`ft.app()` 在 1.0 已被移除，
所以必须锁定 0.28.3，不能装最新的 1.1.x。

```powershell
& "C:/Program Files/Python313/python.exe" -m pip install "flet==0.28.3"
& "C:/Program Files/Python313/python.exe" -m pip show flet
# 看 Version: 必须是 0.28.3
```

### 1.3 项目目录要干净
打包只认 `mobile/` 这个文件夹，不要把 `server.py` 混进来。
正确结构：

```
mobile/
├── main.py            # 入口，底部是 ft.app(target=main)
├── pyproject.toml     # 打包配置，依赖、名字、版本都在这里
├── requirements.txt   # 备用，pyproject.toml 存在时 build 会忽略它
└── build_apk.bat      # 双击一键打包
```

如果你现在是 `C:\Users\GX_FS_lzl\Desktop\py\` 里 `main.py` 和 `server.py`
混在一起，先新建一个文件夹 `mobile/`，只把 `main.py`、`pyproject.toml`
拷进去再打包。

### 1.4 Flutter 和 Android SDK：不用手动装
Flet 打包需要 Flutter SDK 和 Android SDK（JDK 17 + Android SDK），
但你不用手动去官网下一个个装。

第一次跑 `flet build apk` 时，Flet 会自动检测：
- 系统 PATH 里没有 Flutter，就自动下载到 `$HOME/flutter/{版本}`
- 没有 Android Studio，就自动装 Android SDK 到 `%USERPROFILE%\Android\sdk`
- 有 Android Studio，就直接用它自带的 SDK（`%LOCALAPPDATA%\Android\Sdk`）

所以你只要保证网络通、磁盘够，第一次打包慢是正常的。

想提前装好、少踩坑，也可以先装 Android Studio：
1. 去 developer.android.com/studio 下载安装
2. 打开后按默认装好 SDK Platform、SDK Tools
3. 接受一次 SDK 许可协议

## 2. 打包步骤

### 第 1 步：先在电脑上跑通
打包之前，`main.py` 必须能在电脑上正常打开，否则打包出来也是坏的。

```powershell
cd C:\Users\GX_FS_lzl\Desktop\py
# 或者 cd 到你放 mobile 文件夹的路径
& "C:/Program Files/Python313/python.exe" main.py
```

能打开窗口、点“连接”能连上桌面端（`server.py` 要先在另一个窗口跑起来），
再继续打包。

### 第 2 步：改一下 APP 的名字和 IP（可选但建议）
- `pyproject.toml` 里 `product = "Desktop Assistant"` 就是手机桌面上显示的名字，
  想改中文就改成 `"桌面助手"`。
- `main.py` 里 `self.host = "192.168.1.100"` 是默认 IP，
  改成你家电脑的局域网 IP，手机打开就不用每次手动输。
  不改也行，APP 里可以手动输。

### 第 3 步：开始打包
在 `mobile/` 文件夹里，二选一：

**A. 双击一键打包（推荐）**
双击 `build_apk.bat`，它会自动装 0.28.3 并跑打包。

**B. 手动敲命令**
```powershell
cd mobile
& "C:/Program Files/Python313/Scripts/flet.exe" build apk --verbose
```

`--verbose` 是打印详细日志，出错时才看得出来是哪一步卡了。

### 第 4 步：等第一次下载（10-30 分钟）
第一次会依次做：
1. 下载 Flutter SDK（约 1 GB）
2. 下载 / 安装 Android SDK + JDK 17（约 2-3 GB）
3. 下载 Flet 的 Android Python 运行环境
4. 编译你的 `main.py` + `requests` / `websocket-client`
5. 生成 APK

中间不要关窗口、不要断网。看到 `BUILD SUCCESSFUL` 或
`Built build/apk/app-release.apk` 就是成功了。

第二次打包就快很多，一般 2-5 分钟。

### 第 5 步：找到 APK
成功后在：

```
mobile/build/apk/app-release.apk
```

大小一般 30-60 MB，第一次会偏大。

## 3. 装到手机上

### 方法 A：发文件安装（最简单）
1. 把 `app-release.apk` 用微信 / QQ / 数据线发到手机上
2. 在手机上点这个文件安装
3. 手机会提示“未知来源应用”，允许本次安装就行
4. 装好后桌面出现“Desktop Assistant”，打开，填电脑 IP，点连接

### 方法 B：用 adb 安装（适合经常调试）
手机设置 → 关于手机 → 连点 7 下版本号开开发者模式 →
开发者选项 → 打开 USB 调试，手机连电脑，电脑上跑：

```powershell
adb install mobile/build/apk/app-release.apk
```

`adb` 在 Android SDK 的 `platform-tools/` 里，
Flet 自动装的 SDK 路径一般是 `%USERPROFILE%\Android\sdk\platform-tools\adb.exe`。

## 4. 打包后怎么用？
1. 电脑上先跑服务端：`python server.py` 或双击 `DesktopServer.exe`，
   记下它打印的局域网 IP，比如 `192.168.1.100:8000`
2. 手机和电脑连同一个 Wi-Fi
3. 打开 APP，填 IP，点连接
4. 切 Tab 用：消息 / 文件 / 控制 / 桌面

注意：APP 只是客户端，服务端必须在电脑上开着，关了就连不上。

## 5. 常见报错和解决

| 报错 / 现象 | 原因 | 解决 |
|---|---|---|
| `module 'flet' has no attribute 'app'` | 装了 Flet 1.1.x | 降回 `pip install "flet==0.28.3"`，再重新打包 |
| `No module named 'flet'` | 没装 Flet，或装到了另一个 Python | 用 `"C:/Program Files/Python313/python.exe" -m pip install "flet==0.28.3"` |
| `flet: command not found` | Scripts 不在 PATH | 用全路径 `"C:/Program Files/Python313/Scripts/flet.exe" build apk` |
| 第一次打包卡很久、下载失败 | 网络 / 磁盘不够 | 换网络重试，保证 10 GB 空闲，不要关窗口 |
| `SDK license not accepted` | Android SDK 许可没接受 | 装 Android Studio 打开一次，或跑 `sdkmanager --licenses` 接受 |
| `websocket-client / requests has no Android wheel` | 某个依赖没有安卓轮子 | 我们用的 `requests` / `websocket-client` 都是纯 Python，一般没问题；如果报别的库，先去掉它再试 |
| APK 装不上 / 闪退 | 签名或版本问题 | 先打 debug 版试：`flet build apk --debug`，看日志；正式版每次升级要保持同一个签名 |
| 手机连不上桌面端 | 不在同一 Wi-Fi / 防火墙 / IP 错 | 先在电脑浏览器打开 `http://电脑IP:8000/status`，能看到 `{"ok": true}` 再试手机 |

## 6. 更新 APP 怎么办？
改完 `main.py` 后：
1. `pyproject.toml` 里 `version = "1.0.0"` 改成 `1.0.1`，`build_number` 加 1
2. 重新跑 `flet build apk`
3. 把新 APK 发到手机上覆盖安装（不要先卸载，否则数据会丢）

## 7. iPhone 怎么办？
- `flet build ipa` 只能在 macOS 上跑，Windows 打不了 ipa
- 需要 Apple 开发者账号（99 美元/年），个人自用可以用免费账号 + Xcode 真机调试
- 临时方案：先打网页版 `flet build web`，手机浏览器打开就能用，不用安装
