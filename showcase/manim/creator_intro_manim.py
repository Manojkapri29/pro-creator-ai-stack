from manim import *


class CreatorStackIntro(Scene):
    def construct(self):
        self.camera.background_color = "#0b1020"

        title = Text("100% FREE AI + 3D + DATA STACK", font_size=40, weight=BOLD, color=BLUE_B).shift(UP * 1.5)
        subtitle = Text("Blender  •  DuckDB  •  FFmpeg  •  Manim  •  MCP", font_size=24, color=TEAL_A)
        subtitle.next_to(title, DOWN, buff=0.45)

        badges = VGroup(
            RoundedRectangle(corner_radius=0.2, width=2.4, height=1.1, color=BLUE, fill_opacity=0.2),
            RoundedRectangle(corner_radius=0.2, width=2.4, height=1.1, color=PURPLE, fill_opacity=0.2),
            RoundedRectangle(corner_radius=0.2, width=2.4, height=1.1, color=GREEN, fill_opacity=0.2),
            RoundedRectangle(corner_radius=0.2, width=2.4, height=1.1, color=YELLOW, fill_opacity=0.2),
        ).arrange(RIGHT, buff=0.35).shift(DOWN * 1.15)

        labels = VGroup(
            Text("Blender 3D", font_size=20, color=WHITE).move_to(badges[0]),
            Text("DuckDB BI", font_size=20, color=WHITE).move_to(badges[1]),
            Text("YT Studio", font_size=20, color=WHITE).move_to(badges[2]),
            Text("AI + MCP", font_size=20, color=WHITE).move_to(badges[3]),
        )

        self.play(Write(title), run_time=1.0)
        self.play(FadeIn(subtitle, shift=UP * 0.2), run_time=0.7)
        self.play(
            LaggedStart(*[Create(b) for b in badges], lag_ratio=0.15),
            LaggedStart(*[FadeIn(l) for l in labels], lag_ratio=0.15),
            run_time=1.3,
        )
        self.wait(0.8)
