import sublime
import sublime_plugin
import base64
import struct
import zlib
import re
import json
import textwrap
import os
from urllib.parse import quote


PHANTOM_KEY = "phantom_image"
MARK_KEYWORD = r"/\*phantom image([\s\S]*?)\*/"
MARK_KEYWORD2 = r"//phantom image([\s\S]*?)$"

class TestViewListener(sublime_plugin.ViewEventListener):

    def __init__(self, view):
        super().__init__(view)
        self.phantom_set = sublime.PhantomSet(view, PHANTOM_KEY)
        # self._timeout_scheduled = False
        # self._needs_update = False
        self._update()

    @classmethod
    def is_applicable(cls, settings):
        # 只对 Python 语法的视图生效
        # return "Python" in settings.get("syntax", "")
        return True
    
    def on_modified(self):
        # self.view 由系统自动传入
        pass

    def on_post_save(self):
        self._update()

    def on_load(self):
        pass

    def on_load_async(self):
        self._update()

    def on_reload(self):
        pass

    def on_reload_async(self):
        self._update()

    def _update(self):
        
        phantoms = self._genPhantom();
        simple_phantoms = self._genSimplePhantom();
        # simple_phantoms = [];
       
        self.phantom_set.update(phantoms+simple_phantoms);

    def find_graph_description(self):
        return self.view.find_all(MARK_KEYWORD)

    def _genPhantom(self):
        html = ""
        phantoms = []

        for r in self.view.find_all(MARK_KEYWORD):
            raw = self.view.substr(r)
            m = re.match(MARK_KEYWORD, raw)
            if not m:
                continue;
            content = m.group(1).strip();
            try:
                # data = json.loads(content)
                # uri = GraphBitMap(data).to_data_uri()
                # html = f'<img src="{uri}" width="{data['w']}" height="{data['h']}">'
                data = content.splitlines();
                result = {};
                for line in data:
                    line = line.strip()
                    if not line or ":" not in line:
                        continue
                    key, _, value = line.partition(":")
                    result[key.strip()] = value.strip()
                src,img_w,img_h = getFile(self.view, result.get("path"))
                w = result.get('width') if 'width' in result else img_w if img_w is not None else 100
                h = result.get('height') if 'height' in result else img_h if img_w is not None else 100

                html = f'<img src="{src}" width={w} height={h}>' if src is not None else "";
            except json.JSONDecodeError as e:
                html = str(e)

            # accroding content to draw the graph
            phantoms.append(sublime.Phantom(
                sublime.Region(max(r.a,r.b)-2),
                html,
                sublime.LAYOUT_BELOW
                ))
        return phantoms;

    def _genSimplePhantom(self):
        html = ""
        phantoms = []

        for r in self.view.find_all(MARK_KEYWORD2):
            raw = self.view.substr(r)
            m = re.match(MARK_KEYWORD2, raw)
            if not m:
                continue;
            content = m.group(1).strip();
            try:               
                src,img_w,img_h = getFile(self.view, content)
                html = f'<img src="{src}" width={img_w} height={img_h}>' if src is not None else "";
            except json.JSONDecodeError as e:
                html = str(e)

            # accroding content to draw the graph
            phantoms.append(sublime.Phantom(
                sublime.Region(min(r.a,r.b)),
                html,
                sublime.LAYOUT_BELOW
                ))
        return phantoms;

def getFile(view, path):
    file_path = view.file_name();
    if not file_path:
        return None;
    dir_path = os.path.dirname(file_path)
    img_abs = os.path.normpath(os.path.join(dir_path, path))
    if os.path.exists(img_abs):
        w,h = None, None
        try:
            [w,h] = image_size(img_abs);
        except Exception as e:
            print(f"Can not fetch size from {img_abs}");
            raise
            
        return "file://"+quote(img_abs.replace("\\", "/")),w,h
    else:
        print("can not find img ", img_abs);
        return None,None,None

def jpg_size(path):
    with open(path, "rb") as f:
        data = f.read()
    i = 2  # 跳过 FF D8 (SOI)
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i+1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            h = struct.unpack(">H", data[i+5:i+7])[0]
            w = struct.unpack(">H", data[i+7:i+9])[0]
            return w, h
        seg_len = struct.unpack(">H", data[i+2:i+4])[0]
        i += 2 + seg_len
    raise ValueError("no SOF marker")


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])

def image_size(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".png":
        return png_size(path)
    if ext in (".jpg", ".jpeg"):
        return jpg_size(path)
    raise ValueError(f"unsupported: {ext}")

class GraphHtml:
    def __init__(self, data):
        self.w, self.h = w,h = int(data['w']), int(data['h'])
        self.ele_list = [];
        for k,v in data.items():
            if k == 'ele':
                for e in v:
                    if e["type"] == "rect":
                        self.ele_list.append(self.Rect(e))
                    if e.get("type") == "arrow":
                        self.ele_list.append(self.Arrow(e))



    def __str__(self):
        print(self.w,self.h)
        return textwrap.dedent(f"""\
            <html>
            <style>
            body {{
                width: {self.w}px;
                height: {self.h}px;
                padding: 1px;
            }}
            div.row {{
                display: block;
            }}
            div.tile {{
                background-color: white;
                display: inline-block;
                border: 1px inset red;
                font-size:50px;
                position: relative;
            }}
            .rect {{
                border: 2px solid blue;
                position:relative;
            }}
            .anchor {{
                margin:2px;
            }}
            .arrow {{
                margin: 0;
            }}
            .arrorwlineh {{
                display:inline-block;
                width:20px;
                height:5px;
                font-size:10px;
            }}
            .arrowheadright  {{
                border-top-right-radius: 4px;
                border-bottom-right-radius: 4px;
                border-style: solid;
                border-width: 2px;
                font-size: 10px;
            }}
            </style>
            <body>
            {"".join([ str(s) for s in self.ele_list])}
            </body>
            </html>
            """);

    class Rect:
        def __init__(self, data):
            self.data = data
            self.s = data.get('s', '')
            self.x = data.get('x', 0)
            self.y = data.get('y', 0)

        def __str__(self):
            return f'<span class="anchor"><span class="rect" style="top: {self.y}px;left:{self.x}px;">{self.s}</span></span>'

    class Arrow:
        def __init__(self, data):
            pass

        def __str__(self):
            return f'<span class="arrow"><span class="arrorwlineh">--</span><span class="arrowheadright" style="line-height:5px;">&nbsp;</span></span>'
    class BlankTile:
        def __init__(self, w, h):
            self.w, self.h = w, h;
        
        def __str__(self):
            return f'<div class="tile">0</div>'

class GraphBitMap:
    def __init__(self, data, bg=(255,255,255)):
        w, h = data.get('w'), data.get('h')
        self.w, self.h = w, h
        self.px = [bg] * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y*self.w + x] = c

    def rect(self, x, y, w, h, c):
        for yy in range(y, y+h):
            for xx in range(x, x+w):
                self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1-x0), abs(y1-y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2*err
            if e2 > -dy: err -= dy; x0 += sx
            if e2 < dx:  err += dx; y0 += sy

    def to_data_uri(self):
        png = self.encode_png(self.w, self.h, self.px)
        return "data:image/png;base64," + base64.b64encode(png).decode("ascii")

    def encode_png(self, width, height, pixels):
        # pixels: list of (r,g,b) rows flattened, length = width*height
        width, height, pixels = self.w, self.h, self.px
        raw = b""
        for y in range(height):
            raw += b"\x00"  # filter type 0
            row = pixels[y*width:(y+1)*width]
            for r, g, b in row:
                raw += bytes((r, g, b))
        ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n"
                + self._chunk(b"IHDR", ihdr)
                + self._chunk(b"IDAT", zlib.compress(raw, 9))
                + self._chunk(b"IEND", b""))

    def _chunk(self, tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)



def plugin_loaded():
    for window in sublime.windows():
        for view in window.views():
            view.erase_phantoms(PHANTOM_KEY)

# def draw_flow():
#     c = Canvas(220, 140)
#     # 节点1
#     c.rect(60, 10, 100, 30, (230,230,255))
#     # 边框（简化：画四条线）
#     for x in range(60, 160):
#         c.set(x, 10, (100,100,100)); c.set(x, 39, (100,100,100))
#     for y in range(10, 40):
#         c.set(60, y, (100,100,100)); c.set(159, y, (100,100,100))
#     # 连线
#     c.line(110, 40, 110, 70, (100,100,100))
#     # 节点2
#     c.rect(60, 70, 100, 30, (230,230,255))
#     for x in range(60, 160):
#         c.set(x, 70, (100,100,100)); c.set(x, 99, (100,100,100))
#     for y in range(70, 100):
#         c.set(60, y, (100,100,100)); c.set(159, y, (100,100,100))
#     return c.to_data_uri()

