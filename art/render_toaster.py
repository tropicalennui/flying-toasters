#!/usr/bin/env python3
"""Render the winged toaster, or a loose slice of toast, on the graphics card and save it as a PNG.

render_toaster.py picture.png --kind upright --angle 20   one transparent picture
render_toaster.py flying_toasters/assets --frames          every animation frame
"""
import argparse
import ctypes as C
import math
import pathlib

from PIL import Image

P, I = C.c_void_p, C.c_int
VERTEX = b"""#version 300 es
void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2. - 1., 0, 1); }"""


def open_gpu(width, height):
    x11, egl, gl = (C.CDLL(n) for n in ("libX11.so.6", "libEGL.so.1", "libGLESv2.so.2"))
    x11.XOpenDisplay.restype = P
    for name, result, args in (("eglGetPlatformDisplay", P, [C.c_uint, P, P]), ("eglInitialize", I, [P, P, P]),
                               ("eglChooseConfig", I, [P, P, P, I, P]), ("eglCreatePbufferSurface", P, [P, P, P]),
                               ("eglCreateContext", P, [P, P, P, P]), ("eglMakeCurrent", I, [P, P, P, P])):
        getattr(egl, name).restype, getattr(egl, name).argtypes = result, args
    display = egl.eglGetPlatformDisplay(0x31D5, x11.XOpenDisplay(None), None)
    egl.eglInitialize(display, None, None)
    config, count = P(), I()
    want = (I * 13)(0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3021, 8, 0x3038)
    egl.eglChooseConfig(display, want, C.byref(config), 1, C.byref(count))
    surface = egl.eglCreatePbufferSurface(display, config, (I * 5)(0x3057, width, 0x3056, height, 0x3038))
    context = egl.eglCreateContext(display, config, None, (I * 3)(0x3098, 3, 0x3038))
    if not egl.eglMakeCurrent(display, surface, surface, context):
        raise SystemExit("couldn't start the graphics card renderer")
    return gl


def build(gl, fragment):
    program = gl.glCreateProgram()
    for kind, source in ((0x8B31, VERTEX), (0x8B30, fragment)):
        shader = gl.glCreateShader(kind)
        gl.glShaderSource(shader, 1, C.byref(C.c_char_p(source)), None)
        gl.glCompileShader(shader)
        ok, text = I(), C.create_string_buffer(4000)
        gl.glGetShaderiv(shader, 0x8B81, C.byref(ok))
        if not ok.value:
            gl.glGetShaderInfoLog(shader, 4000, None, text)
            raise SystemExit(text.value.decode())
        gl.glAttachShader(program, shader)
    gl.glLinkProgram(program)
    gl.glUseProgram(program)
    return program


class Renderer:
    KINDS = {"toaster": 0, "upright": 1, "flat": 2}

    def __init__(self, width, height):
        self.size = width, height
        self.w, self.h = width * 2, height * 2  # drawn at double size, then shrunk for smooth edges
        self.gl = gl = open_gpu(self.w, self.h)
        self.program = build(gl, pathlib.Path(__file__).with_name("toaster.frag").read_bytes())
        gl.glUniform2f(self.place(b"uSize"), C.c_float(self.w), C.c_float(self.h))
        gl.glViewport(0, 0, self.w, self.h)
        gl.glEnable(0x0C11)

    def place(self, name):
        return self.gl.glGetUniformLocation(self.program, name)

    def draw(self, kind, degrees):
        gl, w, h = self.gl, self.w, self.h
        gl.glUniform1i(self.place(b"uToast"), self.KINDS[kind])
        for name in (b"uFlap", b"uTurn"):
            gl.glUniform1f(self.place(name), C.c_float(math.radians(degrees)))
        for y in range(0, h, 200):  # small tiles keep the desktop responsive
            for x in range(0, w, 200):
                gl.glScissor(x, y, 200, 200)
                gl.glDrawArrays(4, 0, 3)
                gl.glFinish()
        pixels = C.create_string_buffer(w * h * 4)
        gl.glReadPixels(0, 0, w, h, 0x1908, 0x1401, pixels)
        image = Image.frombytes("RGBA", (w, h), pixels.raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        return image.resize(self.size, Image.Resampling.LANCZOS)


# Each set of frames runs between two angles; playback swings back and forth through it.
# (lowest angle, highest angle, number of frames, picture width). Pictures are a little wider
# than the largest size shown on a 1440p monitor, so they're never stretched.
FRAMES = {"toaster": (-25, 45, 48, 864), "upright": (-40, 40, 32, 648), "flat": (-25, 25, 32, 648)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--frames", action="store_true", help="save every animation frame into the folder OUTPUT")
    parser.add_argument("--kind", choices=Renderer.KINDS, default="toaster")
    parser.add_argument("--angle", type=float, default=14, help="wing angle, or how far the slice is turned")
    parser.add_argument("--size", default=None, help="default 1200x1000, or 864x720 for frames")
    args = parser.parse_args()
    size = args.size or ("864x720" if args.frames else "1200x1000")
    renderer = Renderer(*map(int, size.split("x")))
    if not args.frames:
        renderer.draw(args.kind, args.angle).save(args.output)
        return
    args.output.mkdir(parents=True, exist_ok=True)
    for kind, (low, high, count, width) in FRAMES.items():
        for n in range(count):
            angle = low + (high - low) * n / (count - 1)
            image = renderer.draw(kind, angle)
            if image.width != width:
                image = image.resize((width, round(width * image.height / image.width)), Image.Resampling.LANCZOS)
            image.save(args.output / f"{kind}_{n:02}.png")


if __name__ == "__main__":
    main()
