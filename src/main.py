"""
手机端 APP v2 (Python + Flet)
==============================
四个 Tab：
  消息   - 收发数据 / 聊天式消息 (HTTP + WebSocket)
  文件   - 上传文件到桌面，查看 / 下载桌面上的文件
  控制   - 远程控制电脑：鼠标移动/点击、打字、按键、打开应用
  桌面   - 显示桌面截图，定时刷新，点一下鼠标就像看远程桌面

电脑上先测试:
    pip install -r requirements.txt
    flet run main.py
打包 APK:
    flet build apk

版本注意: 本文件按 Flet 0.28 写, 用 ft.app(target=main)。
Flet 1.0+ 已移除 ft.app(), 会报 module 'flet' has no attribute 'app'。
不要升级到 1.x, requirements.txt 已锁定 flet==0.28.3。
想用 1.x 的话, 入口要改成 ft.run(main), Tabs / FilePicker 也要重写。
"""

import base64
import json
import threading
import time

import flet as ft
import requests
import websocket


class DesktopClient:
    def __init__(self):
        self.host = "192.168.1.100"  # 改成你电脑的局域网 IP
        self.port = 8000
        self.ws = None

    @property
    def base_url(self):
        return f"http://{self.host}:{self.port}"

    def test_connection(self):
        try:
            r = requests.get(f"{self.base_url}/status", timeout=5)
            return r.status_code == 200, f"连接成功: {r.json()}" if r.status_code == 200 else f"HTTP {r.status_code}"
        except Exception as e:
            return False, f"连接失败: {e}\n检查: 同一 Wi-Fi / 桌面端已启动 / 防火墙放行 8000"

    def send_message(self, content):
        try:
            r = requests.post(f"{self.base_url}/api/message",
                              json={"type": "text", "content": content, "device": "phone"}, timeout=5)
            return r.status_code == 200, r.json().get("reply", "已发送") if r.status_code == 200 else f"HTTP {r.status_code}"
        except Exception as e:
            return False, f"发送失败: {e}"

    def push_data(self, key, value):
        try:
            r = requests.post(f"{self.base_url}/api/data",
                              json={"key": key, "value": value, "device": "phone"}, timeout=5)
            return r.status_code == 200, r.json()
        except Exception as e:
            return False, str(e)

    def list_files(self):
        try:
            r = requests.get(f"{self.base_url}/api/files", timeout=5)
            return r.json().get("files", []) if r.status_code == 200 else []
        except Exception:
            return []

    def upload_file(self, path, filename):
        try:
            with open(path, "rb") as f:
                r = requests.post(f"{self.base_url}/api/upload",
                                  files={"file": (filename, f)}, timeout=30)
            return r.status_code == 200, r.json() if r.status_code == 200 else f"HTTP {r.status_code}"
        except Exception as e:
            return False, str(e)

    def control(self, action, **kw):
        try:
            r = requests.post(f"{self.base_url}/api/control",
                              json={"action": action, **kw}, timeout=5)
            return r.status_code == 200, r.json().get("reply", "") if r.status_code == 200 else r.text
        except Exception as e:
            return False, str(e)

    def screenshot_b64(self):
        """取一张桌面截图，返回 base64，给 Flet Image 显示"""
        try:
            r = requests.get(f"{self.base_url}/api/screenshot", timeout=5)
            if r.status_code == 200:
                return base64.b64encode(r.content).decode()
        except Exception:
            pass
        return None

    def start_websocket(self, on_message, on_close):
        def _run():
            def _on_message(_ws, message):
                try:
                    data = json.loads(message)
                    on_message(data.get("content", message))
                except Exception:
                    on_message(message)
            self.ws = websocket.WebSocketApp(
                f"ws://{self.host}:{self.port}/ws",
                on_message=_on_message, on_close=lambda *_a: on_close())
            self.ws.run_forever()
        threading.Thread(target=_run, daemon=True).start()

    def send_via_ws(self, content):
        if self.ws:
            self.ws.send(json.dumps({"type": "text", "content": content}))

    def disconnect(self):
        """主动断开 WebSocket，桌面端会收到断开并清理该连接"""
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None


def main(page: ft.Page):
    page.title = "桌面连接助手 v2"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window_width = 400
    page.window_height = 750

    client = DesktopClient()
    chat = ft.ListView(expand=True, spacing=8, auto_scroll=True)
    status_text = ft.Text("未连接", color=ft.Colors.RED)
    ip_field = ft.TextField(label="桌面端局域网 IP", value=client.host, width=200)
    msg_field = ft.TextField(label="输入消息 / 数据", expand=True)
    file_list = ft.ListView(expand=True, spacing=6)
    log_text = ft.Text("", size=12, color=ft.Colors.GREY)
    desktop_img = ft.Image(fit=ft.ImageFit.CONTAIN, expand=True, visible=False)
    watching = {"on": False}

    def add_msg(text, me=False):
        chat.controls.append(ft.Container(
            content=ft.Text(text, color=ft.Colors.WHITE if me else ft.Colors.BLACK),
            bgcolor=ft.Colors.BLUE_400 if me else ft.Colors.GREY_200,
            padding=10, border_radius=10))
        page.update()

    def toast(text):
        log_text.value = text
        page.update()

    # --- 连接 ---
    def connect_click(_e):
        client.host = ip_field.value.strip()
        ok, info = client.test_connection()
        status_text.value = "已连接" if ok else "连接失败"
        status_text.color = ft.Colors.GREEN if ok else ft.Colors.RED
        add_msg(info)
        if ok:
            client.start_websocket(lambda t: add_msg(f"桌面: {t}"),
                                   lambda: toast("WebSocket 已断开"))
            refresh_files()
        page.update()

    def disconnect_click(_e):
        watching["on"] = False
        desktop_img.visible = False
        client.disconnect()
        status_text.value = "未连接"
        status_text.color = ft.Colors.RED
        add_msg("已断开连接")
        page.update()

    def send_click(_e):
        content = msg_field.value.strip()
        if not content:
            return
        add_msg(f"我: {content}", me=True)
        msg_field.value = ""
        page.update()
        if client.ws and getattr(client.ws, "sock", None) and client.ws.sock.connected:
            client.send_via_ws(content)
        else:
            ok, reply = client.send_message(content)
            add_msg(f"桌面: {reply}" if ok else reply)

    # --- 文件 ---
    def refresh_files():
        file_list.controls.clear()
        for f in client.list_files():
            file_list.controls.append(
                ft.ListTile(title=ft.Text(f["name"]),
                            subtitle=ft.Text(f"{f['size']} 字节"),
                            trailing=ft.Icon(ft.Icons.DOWNLOAD)))
        page.update()

    def on_file_picked(e: ft.FilePickerResultEvent):
        if not e.files:
            return
        picked = e.files[0]
        ok, info = client.upload_file(picked.path, picked.name)
        toast(f"上传{'成功' if ok else '失败'}: {picked.name} {info if not ok else ''}")
        if ok:
            refresh_files()

    picker = ft.FilePicker(on_result=on_file_picked)
    page.overlay.append(picker)

    # --- 控制 ---
    def do_control(action, **kw):
        ok, reply = client.control(action, **kw)
        toast(f"{'✓' if ok else '✗'} {reply}")

    type_field = ft.TextField(label="要打到电脑上的文字", expand=True)

    # --- 桌面显示 ---
    def refresh_desktop():
        b64 = client.screenshot_b64()
        if b64:
            desktop_img.src_base64 = b64
            desktop_img.visible = True
            page.update()

    def watch_loop():
        while watching["on"]:
            refresh_desktop()
            time.sleep(2)  # 每 2 秒刷新一次，流畅和流量之间取个平衡

    def toggle_watch(e):
        watching["on"] = not watching["on"]
        e.control.text = "停止显示" if watching["on"] else "开始显示桌面"
        if watching["on"]:
            threading.Thread(target=watch_loop, daemon=True).start()
        page.update()

    tabs = ft.Tabs(selected_index=0, expand=True, tabs=[
        ft.Tab(text="消息", icon=ft.Icons.CHAT, content=ft.Column([
            chat, ft.Row([msg_field, ft.ElevatedButton("发送", on_click=send_click)])])),
        ft.Tab(text="文件", icon=ft.Icons.FOLDER, content=ft.Column([
            ft.Row([ft.ElevatedButton("从手机选文件上传", on_click=lambda _: picker.pick_files()),
                    ft.ElevatedButton("刷新", on_click=lambda _: refresh_files())]),
            file_list])),
        ft.Tab(text="控制", icon=ft.Icons.MOUSE, content=ft.Column([
            ft.Text("鼠标", weight=ft.FontWeight.BOLD),
            ft.Row([ft.ElevatedButton("←", on_click=lambda _: do_control("move", dx=-100)),
                    ft.ElevatedButton("↑", on_click=lambda _: do_control("move", dy=-100)),
                    ft.ElevatedButton("↓", on_click=lambda _: do_control("move", dy=100)),
                    ft.ElevatedButton("→", on_click=lambda _: do_control("move", dx=100))]),
            ft.Row([ft.ElevatedButton("左键", on_click=lambda _: do_control("click")),
                    ft.ElevatedButton("右键", on_click=lambda _: do_control("right_click")),
                    ft.ElevatedButton("双击", on_click=lambda _: do_control("double_click"))]),
            ft.Row([type_field, ft.ElevatedButton("打字", on_click=lambda _: do_control("type", text=type_field.value))]),
            ft.Row([ft.ElevatedButton("回车", on_click=lambda _: do_control("press", key="enter")),
                    ft.ElevatedButton("Esc", on_click=lambda _: do_control("press", key="esc")),
                    ft.ElevatedButton("滚动", on_click=lambda _: do_control("scroll", amount=-300))]),
            ft.Text("打开应用", weight=ft.FontWeight.BOLD),
            ft.Row([ft.ElevatedButton("记事本", on_click=lambda _: do_control("open", app="notepad")),
                    ft.ElevatedButton("计算器", on_click=lambda _: do_control("open", app="calc")),
                    ft.ElevatedButton("文件管理器", on_click=lambda _: do_control("open", app="explorer"))]),
        ], scroll=ft.ScrollMode.AUTO)),
        ft.Tab(text="桌面", icon=ft.Icons.DESKTOP_WINDOWS, content=ft.Column([
            ft.Row([ft.ElevatedButton("开始显示桌面", on_click=toggle_watch),
                    ft.ElevatedButton("刷新一次", on_click=lambda _: refresh_desktop())]),
            desktop_img,
            ft.Text("点桌面图上的位置暂时只做显示；要点击，在“控制”里用方向键移动鼠标再点左键。", size=12, color=ft.Colors.GREY),
        ])),
    ])

    page.add(ft.Column([
        ft.Text("连接 Windows 桌面端", size=22, weight=ft.FontWeight.BOLD),
        ft.Row([ip_field, ft.ElevatedButton("连接", on_click=connect_click),
                ft.ElevatedButton("断开", on_click=disconnect_click)]),
        status_text, log_text,
        ft.Divider(), tabs,
        ft.Text("提示: 手机和电脑要在同一个 Wi-Fi。", size=12, color=ft.Colors.GREY),
    ], expand=True))


if __name__ == "__main__":
    ft.app(target=main)
