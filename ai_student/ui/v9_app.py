"""Typlore V9 modern light desktop application.

The old V5/V7 workbench is retained behind a button in the sidebar.  All
visible pages use the existing services and database; they never replace the
core engine with static placeholders.
"""

from __future__ import annotations

import json
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional

import ai_student_legacy as legacy
from ai_student.importers.content_input import ContentIngestor
from ai_student.importers.multimodal import MultimodalDatasetImporter
from ai_student.integration.legacy_bridge import LegacyV6Bridge
from ai_student.intelligence.mentor import (
    MentorConfig,
    MentorService,
    MentorUnavailable,
    default_transport,
)
from ai_student.services.planner import LearningPlanner
from ai_student.services.trajectory import TrajectoryService
from ai_student.storage.database import TyploreStore


BG = "#F5F7FB"
SIDE = "#FFFFFF"
CARD = "#FFFFFF"
TEXT = "#17202A"
SUB = "#667085"
ACC = "#2F6BFF"
ACC_SOFT = "#EAF1FF"
BORDER = "#E5E9F2"
MUTED = "#98A2B3"
OK = "#2E9E6B"
WARN = "#D28A2B"
BAD = "#C65B5B"
FONT = "Microsoft YaHei UI"


def _asset_path(name: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        root = Path(getattr(sys, "_MEIPASS"))
    else:
        root = Path(__file__).resolve().parents[2]
    return root / "assets" / name


def _round_rect(canvas: tk.Canvas, x1: int, y1: int, x2: int, y2: int, r: int, **kw: Any) -> int:
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kw)


class V9App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.store = TyploreStore()
        self.trajectory = TrajectoryService(self.store)
        self.planner = LearningPlanner(self.store)
        self.content = ContentIngestor()
        self.multimodal = MultimodalDatasetImporter(self.store)
        self.student_id = "student-local"
        self._classic_window = None
        self.classic_engine = legacy.AIStudentEngine()
        self._classic_bridge = LegacyV6Bridge(
            self.store, student_id=self.student_id, display_name="AI学生"
        )
        self._student_busy = False
        self._build()
        self.show_page("home")
        self.refresh()

    def _build(self) -> None:
        self.root.title("AI学生 V9")
        self.root.geometry("1380x860")
        self.root.minsize(1120, 720)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        icon_path = _asset_path("typlore_logo.ico")
        if icon_path.is_file():
            try:
                self.root.iconbitmap(default=str(icon_path))
            except Exception:
                pass

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("V9.Treeview", background="white", fieldbackground="white",
                        foreground=TEXT, borderwidth=0, rowheight=30)
        style.configure("V9.Treeview.Heading", background="#F0F3F8",
                        foreground=SUB, relief="flat", font=(FONT, 9, "bold"))

        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=SIDE, width=236, highlightbackground=BORDER,
                           highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg=SIDE)
        brand.pack(anchor="w", fill="x", padx=(14, 8), pady=(24, 22))
        logo_path = _asset_path("typlore_logo_64.png")
        self._brand_logo = None
        try:
            from PIL import Image, ImageTk

            image = Image.open(logo_path).convert("RGBA").resize(
                (56, 56), Image.Resampling.LANCZOS
            )
            self._brand_logo = ImageTk.PhotoImage(image)
            tk.Label(brand, image=self._brand_logo, bg=SIDE).pack(side="left")
        except Exception:
            tk.Label(brand, text="△", bg=SIDE, fg=ACC,
                     font=(FONT, 34, "bold")).pack(side="left")
        brand_text = tk.Frame(brand, bg=SIDE)
        brand_text.pack(side="left", padx=(8, 0))
        tk.Label(brand_text, text="Typlore", bg=SIDE, fg=TEXT,
                 font=(FONT, 11, "bold"), anchor="w").pack(anchor="w")
        tk.Label(brand_text, text="探普龙", bg=SIDE, fg=SUB,
                 font=(FONT, 9), anchor="w").pack(anchor="w", pady=(1, 0))

        nav_items = [
            ("home", "首页", "⌂"),
            ("mentor", "AI 导师", "✦"),
            ("student", "AI 学生", "◉"),
            ("plan", "学习计划", "▦"),
            ("nine", "九字秘法", "✧"),
            ("knowledge", "知识库", "▤"),
            ("archive", "成长档案", "◷"),
            ("report", "学习报告", "▥"),
            ("settings", "系统设置", "⚙"),
        ]
        self.nav_buttons: Dict[str, tk.Button] = {}
        for key, label, icon in nav_items:
            button = tk.Button(
                sidebar, text=f"  {icon}  {label}", command=lambda k=key: self.show_page(k),
                bg=SIDE, fg=SUB, activebackground=ACC_SOFT, activeforeground=ACC,
                relief="flat", anchor="w", padx=16, pady=12, font=(FONT, 10),
                cursor="hand2", bd=0,
            )
            button.pack(fill="x")
            self.nav_buttons[key] = button
        tk.Label(sidebar, text="当前学生：student-local", bg=SIDE, fg=MUTED,
                 font=(FONT, 8)).pack(side="bottom", anchor="w", padx=20, pady=(0, 2))
        tk.Label(sidebar, text="本地存储 · SQLite", bg=SIDE, fg=MUTED,
                 font=(FONT, 8)).pack(side="bottom", anchor="w", padx=20, pady=(0, 12))

        body = tk.Frame(shell, bg=BG)
        body.pack(side="left", fill="both", expand=True)
        self.body = body
        self.page_frames: Dict[str, tk.Frame] = {}
        for key, _label, _icon in nav_items:
            frame = tk.Frame(body, bg=BG)
            self.page_frames[key] = frame
        self._build_home(self.page_frames["home"])
        self._build_mentor(self.page_frames["mentor"])
        self._build_student(self.page_frames["student"])
        self._build_plan(self.page_frames["plan"])
        self._build_nine(self.page_frames["nine"])
        self._build_knowledge(self.page_frames["knowledge"])
        self._build_archive(self.page_frames["archive"])
        self._build_report(self.page_frames["report"])
        self._build_settings(self.page_frames["settings"])

    def show_page(self, key: str) -> None:
        for name, frame in self.page_frames.items():
            frame.pack_forget()
            self.nav_buttons[name].configure(bg=SIDE, fg=SUB)
        self.page_frames[key].pack(fill="both", expand=True, padx=30, pady=24)
        self.nav_buttons[key].configure(bg=ACC_SOFT, fg=ACC)
        self.refresh()

    def _card(self, parent: tk.Widget, title: str, value: str, note: str = "") -> tk.Frame:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        tk.Label(card, text=title, bg=CARD, fg=SUB, font=(FONT, 9)).pack(
            anchor="w", padx=16, pady=(14, 2)
        )
        tk.Label(card, text=value, bg=CARD, fg=TEXT, font=(FONT, 18, "bold")).pack(
            anchor="w", padx=16
        )
        if note:
            tk.Label(card, text=note, bg=CARD, fg=MUTED, font=(FONT, 8)).pack(
                anchor="w", padx=16, pady=(2, 14)
            )
        return card

    def _build_home(self, page: tk.Frame) -> None:
        tk.Label(page, text="早上好，今天准备学习什么？", bg=BG, fg=TEXT,
                 font=(FONT, 24, "bold")).pack(anchor="w")
        tk.Label(page, text="让每一天的学习，都成为成长的一部分。", bg=BG, fg=SUB,
                 font=(FONT, 12)).pack(anchor="w", pady=(4, 18))

        prompt = tk.Frame(page, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        prompt.pack(fill="x")
        self._home_placeholder = "告诉 AI 导师，你今天想学习什么，或者遇到了什么问题……"
        self.home_input = tk.Entry(
            prompt, bg=CARD, fg=MUTED, relief="flat", font=(FONT, 10),
            insertbackground=TEXT,
        )
        self.home_input.pack(side="left", fill="x", expand=True, padx=16, pady=12)
        self.home_input.insert(0, self._home_placeholder)
        self.home_input.bind("<FocusIn>", self._home_focus_in)
        self.home_input.bind("<FocusOut>", self._home_focus_out)
        self.home_input.bind("<Return>", lambda _event: self._send_home())
        tk.Button(prompt, text="📎", command=self._pick_home_file, bg=CARD, fg=ACC,
                  relief="flat", font=(FONT, 11), cursor="hand2", bd=0).pack(
            side="right", padx=(0, 4), pady=10
        )
        tk.Button(prompt, text="发送", command=self._send_home, bg=ACC,
                  fg="white", relief="flat", padx=16, pady=10, font=(FONT, 10, "bold"),
                  cursor="hand2", bd=0).pack(side="right", padx=8, pady=10)

        shortcuts = tk.Frame(page, bg=BG)
        shortcuts.pack(fill="x", pady=(14, 18))
        for label, key in (("开始学习", "plan"), ("制定计划", "plan"),
                           ("使用九字秘法", "nine")):
            tk.Button(shortcuts, text=label, command=lambda k=key: self.show_page(k),
                      bg=CARD, fg=TEXT, activebackground=ACC_SOFT, relief="flat",
                      padx=18, pady=12, font=(FONT, 10), cursor="hand2",
                      highlightbackground=BORDER, highlightthickness=1, bd=0).pack(
                side="left", padx=(0, 10)
            )

        cards = tk.Frame(page, bg=BG)
        cards.pack(fill="x")
        self.home_cards = {
            "events": self._card(cards, "今日学习进度", "0", "学习事件"),
            "goal": self._card(cards, "当前学习目标", "尚未设置", "学生档案"),
            "recent": self._card(cards, "最近成长记录", "暂无", "成长档案"),
            "advice": self._card(cards, "AI 导师建议", "生成诊断", "离线规则"),
        }
        for card in self.home_cards.values():
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.recent_label = tk.Label(page, text="最近学习活动", bg=BG, fg=TEXT,
                                     font=(FONT, 12, "bold"))
        self.recent_label.pack(anchor="w", pady=(22, 8))
        self.recent_text = tk.Text(page, bg=CARD, fg=TEXT, relief="flat",
                                   font=(FONT, 9), height=7, highlightbackground=BORDER,
                                   highlightthickness=1)
        self.recent_text.pack(fill="x")
        self.recent_text.configure(state="disabled")

    def _build_mentor(self, page: tk.Frame) -> None:
        header = tk.Frame(page, bg=BG)
        header.pack(fill="x")
        tk.Label(header, text="AI 导师", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            side="left"
        )
        self.mentor_model = ttk.Combobox(header, values=["离线规则", "外部模型"],
                                         width=12, state="readonly")
        self.mentor_model.current(0)
        self.mentor_model.pack(side="right")
        self.mentor_text = tk.Text(page, bg=CARD, fg=TEXT, relief="flat",
                                   font=(FONT, 10), wrap="word", highlightbackground=BORDER,
                                   highlightthickness=1)
        self.mentor_text.pack(fill="both", expand=True, pady=(14, 10))
        self.mentor_text.configure(state="disabled")
        entry = tk.Frame(page, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        entry.pack(fill="x")
        self.mentor_input = tk.Entry(entry, bg=CARD, fg=TEXT, relief="flat",
                                     font=(FONT, 10))
        self.mentor_input.pack(side="left", fill="x", expand=True, padx=14, pady=12)
        self.mentor_input.bind("<Return>", lambda _event: self._send_mentor())
        tk.Button(entry, text="发送", command=self._send_mentor, bg=ACC, fg="white",
                  relief="flat", padx=18, pady=10, font=(FONT, 10, "bold")).pack(
            side="right", padx=8
        )

    def _build_plan(self, page: tk.Frame) -> None:
        tk.Label(page, text="学习计划", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        tk.Button(page, text="刷新计划", command=self._refresh_plan, bg=ACC, fg="white",
                  relief="flat", padx=14, pady=8, font=(FONT, 9, "bold")).pack(
            anchor="w", pady=(8, 10)
        )
        self.plan_text = tk.Text(page, bg=CARD, fg=TEXT, relief="flat",
                                 font=(FONT, 10), wrap="word", highlightbackground=BORDER,
                                 highlightthickness=1)
        self.plan_text.pack(fill="both", expand=True)
        self.plan_text.configure(state="disabled")

    def _build_student(self, page: tk.Frame) -> None:
        header = tk.Frame(page, bg=BG)
        header.pack(fill="x")
        tk.Label(header, text="AI 学生", bg=BG, fg=TEXT,
                 font=(FONT, 20, "bold")).pack(side="left")
        tk.Button(
            header, text="刷新状态", command=self._refresh_student,
            bg=ACC, fg="white", relief="flat", padx=14, pady=8,
            font=(FONT, 9, "bold"), cursor="hand2",
        ).pack(side="right")
        tk.Label(
            page,
            text="从一个空白学生开始，记录知识、认知、学习状态与长期记忆。",
            bg=BG, fg=SUB, font=(FONT, 10),
        ).pack(anchor="w", pady=(4, 14))
        cards = tk.Frame(page, bg=BG)
        cards.pack(fill="x")
        self.student_cards = {
            "goal": self._card(cards, "学习目标", "尚未设置", "当前目标"),
            "knowledge": self._card(cards, "知识状态", "0", "已记录知识点"),
            "cognitive": self._card(cards, "认知状态", "待观察", "注意力 / 疲劳 / 动机 / 困惑"),
            "memory": self._card(cards, "学习记忆", "0", "已知堵点"),
        }
        for card in self.student_cards.values():
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        progress_card = tk.Frame(
            page, bg=CARD, highlightbackground=BORDER, highlightthickness=1
        )
        progress_card.pack(fill="x", pady=(14, 0))
        top = tk.Frame(progress_card, bg=CARD)
        top.pack(fill="x", padx=16, pady=(12, 6))
        tk.Label(top, text="4380 天成长进度", bg=CARD, fg=TEXT,
                 font=(FONT, 10, "bold")).pack(side="left")
        self.progress_text = tk.Label(top, text="0 / 4380 天", bg=CARD, fg=SUB,
                                      font=(FONT, 9))
        self.progress_text.pack(side="right")
        self.student_progress = ttk.Progressbar(
            progress_card, maximum=4380, mode="determinate", length=500
        )
        self.student_progress.pack(fill="x", padx=16, pady=(0, 8))
        self.timeline_text = tk.Label(
            progress_card, text="正在读取双时间轴……", bg=CARD, fg=SUB,
            font=(FONT, 9), justify="left", anchor="w",
        )
        self.timeline_text.pack(fill="x", padx=16, pady=(0, 12))

        controls = tk.Frame(page, bg=BG)
        controls.pack(fill="x", pady=(10, 0))
        for text, command in (
            ("继续学习 30 天", lambda: self._run_classic_simulation(30)),
            ("跑完 4380 天", lambda: self._run_classic_simulation(4380)),
            ("生成 4380 天数据集", self._generate_4380_dataset),
            ("同步到 V9 数据库", self._sync_classic_to_v9),
            ("打开高级经典工作台", self.open_classic),
        ):
            tk.Button(
                controls, text=text, command=command, bg=ACC_SOFT, fg=ACC,
                activebackground=ACC, activeforeground="white", relief="flat",
                padx=12, pady=8, font=(FONT, 8, "bold"), cursor="hand2",
            ).pack(side="left", padx=(0, 7))
        self.student_action_status = tk.Label(
            page, text="", bg=BG, fg=SUB, font=(FONT, 8), anchor="w"
        )
        self.student_action_status.pack(fill="x", pady=(5, 0))

        self.student_summary = tk.Text(
            page, bg=CARD, fg=TEXT, relief="flat", font=(FONT, 10),
            wrap="word", highlightbackground=BORDER, highlightthickness=1,
        )
        self.student_summary.pack(fill="both", expand=True, pady=(10, 0))
        self.student_summary.configure(state="disabled")

    def _build_nine(self, page: tk.Frame) -> None:
        tk.Label(page, text="九字秘法", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        tk.Label(page, text="普攻：删、解、列　　连招：秒、分、合　　大招：推、创、造",
                 bg=BG, fg=SUB, font=(FONT, 10)).pack(anchor="w", pady=(4, 14))
        self.nine_cards = []
        grid = tk.Frame(page, bg=BG)
        grid.pack(fill="both", expand=True)
        arts = getattr(legacy, "NINE_ARTS", [])
        for index, art in enumerate(arts[:9]):
            row, col = divmod(index, 3)
            card = tk.Frame(grid, bg=CARD, highlightbackground=BORDER,
                            highlightthickness=1)
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            tk.Label(card, text=art.get("ch", ""), bg=CARD, fg=ACC,
                     font=(FONT, 22, "bold")).pack(anchor="w", padx=16, pady=(14, 0))
            tk.Label(card, text=art.get("name", ""), bg=CARD, fg=TEXT,
                     font=(FONT, 11, "bold")).pack(anchor="w", padx=16, pady=(2, 0))
            tk.Label(card, text=art.get("tip", ""), bg=CARD, fg=SUB,
                     font=(FONT, 8), wraplength=220, justify="left").pack(
                anchor="w", padx=16, pady=(4, 14)
            )
            self.nine_cards.append(card)
        for i in range(3):
            grid.grid_columnconfigure(i, weight=1)
        for i in range(3):
            grid.grid_rowconfigure(i, weight=1)

    def _build_knowledge(self, page: tk.Frame) -> None:
        tk.Label(page, text="知识库", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        tk.Button(page, text="导入教材 / 课件", command=self._import_content,
                  bg=ACC, fg="white", relief="flat", padx=14, pady=8,
                  font=(FONT, 9, "bold")).pack(anchor="w", pady=(8, 10))
        self.knowledge_tree = ttk.Treeview(page, columns=("id", "name", "subject"),
                                           show="headings", style="V9.Treeview")
        for col, label in (("id", "编号"), ("name", "知识点"), ("subject", "学科")):
            self.knowledge_tree.heading(col, text=label)
            self.knowledge_tree.column(col, width=180, anchor="w")
        self.knowledge_tree.pack(fill="both", expand=True)

    def _build_archive(self, page: tk.Frame) -> None:
        tk.Label(page, text="成长档案", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        self.archive_tree = ttk.Treeview(page, columns=("time", "type", "subject", "origin"),
                                         show="headings", style="V9.Treeview")
        for col, label in (("time", "时间"), ("type", "类型"), ("subject", "学科"),
                           ("origin", "来源")):
            self.archive_tree.heading(col, text=label)
            self.archive_tree.column(col, width=160, anchor="w")
        self.archive_tree.pack(fill="both", expand=True)

    def _build_report(self, page: tk.Frame) -> None:
        tk.Label(page, text="学习报告", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        tk.Button(page, text="生成离线诊断", command=self._generate_report,
                  bg=ACC, fg="white", relief="flat", padx=14, pady=8,
                  font=(FONT, 9, "bold")).pack(anchor="w", pady=(8, 10))
        self.report_text = tk.Text(page, bg=CARD, fg=TEXT, relief="flat",
                                   font=(FONT, 10), wrap="word", highlightbackground=BORDER,
                                   highlightthickness=1)
        self.report_text.pack(fill="both", expand=True)
        self.report_text.configure(state="disabled")

    def _build_settings(self, page: tk.Frame) -> None:
        tk.Label(page, text="系统设置", bg=BG, fg=TEXT, font=(FONT, 20, "bold")).pack(
            anchor="w"
        )
        self.settings_vars = {
            "provider": tk.StringVar(value="remote"),
            "base_url": tk.StringVar(),
            "model": tk.StringVar(),
            "api_key": tk.StringVar(),
        }
        saved = self.store.get_setting("llm_provider", {})
        if isinstance(saved, dict):
            for key in self.settings_vars:
                if saved.get(key):
                    self.settings_vars[key].set(str(saved[key]))
        fields = tk.Frame(page, bg=BG)
        fields.pack(fill="x", pady=12)
        for row, (key, label) in enumerate(
            (("provider", "Provider"), ("base_url", "Base URL"), ("model", "Model"),
             ("api_key", "API Key"))
        ):
            tk.Label(fields, text=label, bg=BG, fg=SUB, font=(FONT, 9)).grid(
                row=row, column=0, sticky="w", padx=(0, 8), pady=5
            )
            tk.Entry(fields, textvariable=self.settings_vars[key], bg=CARD, fg=TEXT,
                     relief="flat", show="*" if key == "api_key" else "").grid(
                row=row, column=1, sticky="ew", pady=5
            )
        fields.grid_columnconfigure(1, weight=1)
        tk.Label(
            page,
            text="DeepSeek 示例：Provider 填 deepseek，Base URL 填 https://api.deepseek.com，Model 填 deepseek-chat，然后粘贴 API Key。",
            bg=BG, fg=SUB, font=(FONT, 9), justify="left", wraplength=760,
        ).pack(anchor="w", pady=(4, 10))
        actions = tk.Frame(page, bg=BG)
        actions.pack(anchor="w")
        tk.Button(actions, text="一键填入 DeepSeek", command=self._apply_deepseek_preset,
                  bg=ACC_SOFT, fg=ACC, relief="flat", padx=14, pady=8,
                  font=(FONT, 9, "bold")).pack(side="left", padx=(0, 8))
        tk.Button(actions, text="保存配置", command=self._save_settings, bg=ACC, fg="white",
                  relief="flat", padx=14, pady=8, font=(FONT, 9, "bold")).pack(
            side="left"
        )

    def refresh(self) -> None:
        try:
            summary = self.store.summary()
            self.home_cards["events"].winfo_children()[1].configure(
                text=str(summary.get("learning_events", 0))
            )
            states = self.store.get_knowledge_states(self.student_id)
            self.home_cards["recent"].winfo_children()[1].configure(
                text=str(len(states)) + " 个知识点"
            )
            self._refresh_archive()
            self._refresh_knowledge()
            self._refresh_student()
        except Exception:
            pass

    @staticmethod
    def _card_value(card: tk.Frame, value: str) -> None:
        children = card.winfo_children()
        if len(children) >= 2:
            children[1].configure(text=value)

    def _refresh_student(self) -> None:
        try:
            self._refresh_classic_progress()
            current = self.store.get_current_state(self.student_id)
            states = self.store.get_knowledge_states(self.student_id)
            events = self.store.query_events(self.student_id, limit=8)
            if current is None:
                self._card_value(self.student_cards["goal"], "尚未建立")
                self._card_value(self.student_cards["knowledge"], "0")
                self._card_value(self.student_cards["cognitive"], "待观察")
                self._card_value(self.student_cards["memory"], "0")
                summary = (
                    "AI 学生当前还没有状态快照。\n\n"
                    "请先在首页开始学习、记录一次学习，或在经典工作台运行学习活动。"
                )
                self._set_text(self.student_summary, summary)
                return
            state = current.state or {}
            goal = state.get("current_goal") or "尚未设置"
            cognitive = state.get("cognitive_state") or {}
            memory = state.get("memory_state") or {}
            blockers = memory.get("known_blockers") or []
            self._card_value(self.student_cards["goal"], str(goal)[:18])
            self._card_value(self.student_cards["knowledge"], str(len(states)))
            if cognitive:
                self._card_value(
                    self.student_cards["cognitive"],
                    "专注 %d%%" % round(float(cognitive.get("attention", 0)) * 100),
                )
            else:
                self._card_value(self.student_cards["cognitive"], "待观察")
            self._card_value(self.student_cards["memory"], str(len(blockers)))
            lines = [
                "学生编号：" + self.student_id,
                "当前状态版本：" + str(current.state_version),
                "更新时间：" + str(current.updated_at),
                "数据来源：" + str(current.data_origin),
                "学习目标：" + str(goal),
                "",
                "认知状态",
                json.dumps(cognitive, ensure_ascii=False, indent=2),
                "",
                "学习状态",
                json.dumps(state.get("learning_state") or {}, ensure_ascii=False, indent=2),
                "",
                "长期记忆与已知堵点",
                json.dumps(memory, ensure_ascii=False, indent=2)[:3000],
                "",
                "最近学习事件",
            ]
            for event in events:
                lines.append(
                    f"• {event.timestamp}  {event.subject}  {event.event_type}  "
                    f"[{event.data_origin}]"
                )
            self._set_text(self.student_summary, "\n".join(lines))
        except Exception as exc:
            self._set_text(self.student_summary, "AI 学生状态读取失败：" + str(exc))

    def _refresh_classic_progress(self) -> None:
        engine = self.classic_engine
        day = max(0, min(4380, int(engine.real_day)))
        self.student_progress.configure(value=day)
        self.progress_text.configure(text=f"{day} / 4380 天")
        try:
            equiv, gap, score, ideal = engine.dual_timeline()
            rating = engine.level_rating()
            direction = "领先" if gap > 0 else "落后" if gap < 0 else "持平"
            self.timeline_text.configure(
                text=(
                    f"现实成长分 {score:.2f}/5 · 同龄榜样 {ideal:.2f}/5 · "
                    f"等效榜样 {legacy.age_str(equiv)} · {direction} {abs(int(gap))} 天 · "
                    f"{rating.get('level_realm_emoji', '')}{rating.get('level_realm_name', '')}"
                    f" · 榜位 {rating.get('rank', 0)}/100"
                )
            )
        except Exception as exc:
            self.timeline_text.configure(text="双时间轴读取失败：" + str(exc))

    def _run_classic_simulation(self, days: int) -> None:
        if self._student_busy:
            return
        self._student_busy = True
        self.student_action_status.configure(text=f"正在模拟学习 {days} 天……")

        def work() -> None:
            try:
                done = self.classic_engine.simulate_days(int(days), chunk=80)
                self.root.after(
                    0,
                    lambda: self._finish_classic_simulation(
                        f"已完成 {done} 天模拟学习。"
                    ),
                )
            except Exception as exc:
                self.root.after(
                    0,
                    lambda message=str(exc): self._finish_classic_simulation(
                        "模拟失败：" + message
                    ),
                )

        threading.Thread(target=work, daemon=True).start()

    def _finish_classic_simulation(self, message: str) -> None:
        self._student_busy = False
        self.student_action_status.configure(text=message)
        self._refresh_classic_progress()
        self._refresh_student()

    def _sync_classic_to_v9(self) -> None:
        if self._student_busy:
            return
        self._student_busy = True
        self.student_action_status.configure(text="正在同步经典成长数据到 V9 数据库……")

        def work() -> None:
            try:
                stats = self._classic_bridge.sync_engine(
                    self.classic_engine, take_snapshot=True
                )
                message = (
                    "同步完成：新增事件 %d，评估 %d，技能更新 %d。"
                    % (
                        stats.get("new_events", 0),
                        stats.get("new_assessments", 0),
                        stats.get("updated_skills", 0),
                    )
                )
            except Exception as exc:
                message = "同步失败：" + str(exc)
            self.root.after(0, lambda: self._finish_classic_simulation(message))

        threading.Thread(target=work, daemon=True).start()

    def _generate_4380_dataset(self) -> None:
        if self._student_busy:
            return
        folder = filedialog.askdirectory(title="选择 4380 天数据集保存目录")
        if not folder:
            return
        self._student_busy = True
        self.student_action_status.configure(
            text="正在生成 4380 天成长数据集，请稍候……"
        )

        def work() -> None:
            try:
                engine = legacy.AIStudentEngine()
                engine.grade_idx = 0
                engine.simulate_days(4380, chunk=200)
                vault = legacy.DataVault()
                vault.root = str(Path(folder))
                vault.ensure()
                csv_path = vault.save_csv(engine)
                trajectory = vault.save_learning_trajectory(engine)
                days, total = vault.build_all_docs(engine)
                message = (
                    f"4380 天数据集已生成：{days}/{total} 份日档案。"
                    f"\n轨迹：{csv_path}\n学习记录：{trajectory}"
                )
            except Exception as exc:
                message = "4380 天数据集生成失败：" + str(exc)
            self.root.after(0, lambda: self._finish_classic_simulation(message))

        threading.Thread(target=work, daemon=True).start()

    def _refresh_plan(self) -> None:
        try:
            actions = self.planner.plan(self.student_id)
            lines = ["今日候选任务", "=" * 32]
            for action in actions:
                lines.append(f"• {action['action']}：{action['target']}")
                lines.append(f"  理由：{action['reason']}")
            self._set_text(self.plan_text, "\n".join(lines))
        except Exception as exc:
            self._set_text(self.plan_text, "计划读取失败：" + str(exc))

    def _send_mentor(self) -> None:
        prompt = self.mentor_input.get().strip()
        if not prompt:
            return
        self._append_mentor("学生：\n" + prompt + "\n")
        self.mentor_input.delete(0, "end")
        self._append_mentor("AI 导师：正在思考……\n")
        threading.Thread(
            target=self._mentor_worker, args=(prompt,), daemon=True
        ).start()

    def _offline_answer(self, prompt: str) -> str:
        actions = self.planner.plan(self.student_id)
        suggestions = "；".join(
            action["action"] + "：" + action["target"] for action in actions[:3]
        ) or "先记录一次学习，再生成建议"
        return (
            "当前是离线规则模式，未调用外部大模型。\n"
            + "你的问题：" + prompt + "\n"
            + "根据当前学生状态，建议优先尝试：" + suggestions + "\n"
            + "如果要使用 DeepSeek，请进入左侧“系统设置”，点击“一键填入 DeepSeek”，粘贴 API Key 并保存，再在 AI 导师右上角选择“外部模型”。"
        )

    def _mentor_worker(self, prompt: str) -> None:
        try:
            if self.mentor_model.get() == "外部模型":
                config = MentorConfig(
                    provider=self.settings_vars["provider"].get(),
                    base_url=self.settings_vars["base_url"].get(),
                    model=self.settings_vars["model"].get(),
                    api_key=self.settings_vars["api_key"].get(),
                )
                config.validate()
                state = self.store.get_current_state(self.student_id)
                context = (
                    "当前学生状态：" + json.dumps(state.state, ensure_ascii=False)[:4000]
                    if state is not None else "当前尚无学生状态，请用中文给出可执行的学习建议。"
                )
                messages = [
                    {
                        "role": "system",
                        "content": (
                            "你是 Typlore AI学生的导师。基于学生真实记录回答，"
                            "区分 real/simulated/inferred/self_reported；不要编造数据。"
                            "用简洁中文给出下一步行动。\n" + context
                        ),
                    },
                    {"role": "user", "content": prompt},
                ]
                answer = default_transport(config, messages)
            else:
                answer = self._offline_answer(prompt)
            self.root.after(
                0, lambda text=answer: self._append_mentor("AI 导师：\n" + text + "\n\n")
            )
        except MentorUnavailable as exc:
            fallback = self._offline_answer(prompt)
            self.root.after(
                0,
                lambda message=str(exc), text=fallback: self._append_mentor(
                    "模型不可用：" + message + "\n已回退到离线规则。\n"
                    + "AI 导师：\n" + text + "\n\n"
                ),
            )
        except Exception as exc:
            self.root.after(0, lambda: self._append_mentor("诊断失败：" + str(exc) + "\n"))

    def _append_mentor(self, text: str) -> None:
        self.mentor_text.configure(state="normal")
        self.mentor_text.insert("end", text)
        self.mentor_text.see("end")
        self.mentor_text.configure(state="disabled")

    def _home_open_mentor(self) -> None:
        self.show_page("mentor")

    def _home_focus_in(self, _event: Any = None) -> None:
        if self.home_input.get() == self._home_placeholder:
            self.home_input.delete(0, "end")
            self.home_input.configure(fg=TEXT)

    def _home_focus_out(self, _event: Any = None) -> None:
        if not self.home_input.get().strip():
            self.home_input.insert(0, self._home_placeholder)
            self.home_input.configure(fg=MUTED)

    def _send_home(self) -> None:
        value = self.home_input.get().strip()
        if not value or value == self._home_placeholder:
            return
        self.home_input.delete(0, "end")
        self.home_input.insert(0, self._home_placeholder)
        self.home_input.configure(fg=MUTED)
        self.show_page("mentor")
        self.mentor_input.insert(0, value)
        self._send_mentor()

    def _pick_home_file(self) -> None:
        self._import_content()

    def _import_content(self) -> None:
        paths = filedialog.askopenfilenames(
            title="导入学习资料",
            filetypes=[("学习资料", "*.txt *.md *.json *.jsonl *.csv *.docx *.pptx *.pdf"),
                       ("多媒体", "*.mp4 *.mov *.mkv *.mp3 *.wav *.png *.jpg"),
                       ("所有文件", "*.*")],
        )
        if not paths:
            return
        documents = self.content.inspect_many([Path(path) for path in paths])
        messagebox.showinfo(
            "V9 导入结果",
            "已解析 %d 个文件。\n" % len(documents)
            + "文本文件会进入知识库；多模态文件会登记模态，等待解析器。",
            parent=self.root,
        )
        self.refresh()

    def _refresh_knowledge(self) -> None:
        for item in self.knowledge_tree.get_children():
            self.knowledge_tree.delete(item)
        for point in self.store.list_knowledge_points():
            self.knowledge_tree.insert(
                "", "end",
                values=(point["knowledge_id"], point["name"], point["subject"]),
            )

    def _refresh_archive(self) -> None:
        for item in self.archive_tree.get_children():
            self.archive_tree.delete(item)
        for event in self.store.query_events(self.student_id, limit=120):
            self.archive_tree.insert(
                "", "end",
                values=(event.timestamp, event.event_type, event.subject,
                        event.data_origin),
            )

    def _generate_report(self) -> None:
        try:
            result = MentorService(self.store).offline_diagnose(self.student_id)
            self._set_text(self.report_text, result.markdown)
        except Exception as exc:
            self._set_text(self.report_text, "报告生成失败：" + str(exc))

    def _save_settings(self) -> None:
        self.store.set_setting(
            "llm_provider",
            {key: value.get() for key, value in self.settings_vars.items()},
        )
        if self.settings_vars["api_key"].get().strip():
            self.mentor_model.set("外部模型")
        messagebox.showinfo(
            "V9",
            "模型配置已保存到本地数据库。\n请在“AI 导师”右上角选择“外部模型”。",
            parent=self.root,
        )

    def _apply_deepseek_preset(self) -> None:
        self.settings_vars["provider"].set("deepseek")
        self.settings_vars["base_url"].set("https://api.deepseek.com")
        self.settings_vars["model"].set("deepseek-chat")
        messagebox.showinfo(
            "DeepSeek 配置",
            "已填入 DeepSeek 地址和模型。请把 DeepSeek API Key 粘贴到 API Key 输入框，然后点击“保存配置”。",
            parent=self.root,
        )

    @staticmethod
    def _set_text(widget: tk.Text, value: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def open_classic(self) -> None:
        if self._classic_window is not None and self._classic_window.winfo_exists():
            self._classic_window.deiconify()
            self._classic_window.lift()
            return
        top = tk.Toplevel(self.root)
        top.title("AI学生 · 经典工作台")
        top.geometry("1600x980")
        top.configure(bg=legacy.BG)
        try:
            legacy.App(top)
        except Exception as exc:
            messagebox.showerror("经典工作台", str(exc), parent=self.root)
            top.destroy()
            return
        self._classic_window = top

    def close(self) -> None:
        try:
            self.store.close()
        finally:
            self.root.destroy()
