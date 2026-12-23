import time
import os
import uuid
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw
import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox, simpledialog, filedialog
import shutil
import threading

try:
    import pygame
except ImportError:
    pygame = None

from ..config import MUSIC_TRACKS, UNLOCK_THRESHOLDS
from ..models.study import (FocusMusic, FocusSession, StudySessionRecord,
                            StudyStatistics, FeatureUnlock, QuickNote)
from ..models.focus_validation import FocusValidation
from ..models.learning import Flashcard
from ..models.community import CommunityManager
from ..models.progress import ProgressManager
from ..services.api_bank import QuestionAPI
from ..services.ai_generator import AIQuestionGenerator

from ..services.storage import DataManager
from ..models.chatbot import StudyChatbot
from ..models.accounts import AccountManager


class MagerLessGUI(ctk.CTk):

                                 
    BG_MAIN = "#F6F2FF"
    BG_SIDEBAR = "#F1EAFF"
    BG_CARD = "#FFFFFF"
    BG_SOFT = "#EFE8FF"
    BG_PILL = "#EBE2FF"
    BORDER_SOFT = "#E7DCFF"
    PURPLE_PRIMARY = "#7D4CC9"
    PURPLE_DARK = "#683BB3"
    PURPLE_LIGHT = "#A882E6"
    PURPLE_TRACK = "#E5DAF9"
    TEXT_DARK = "#2B1B47"
    TEXT_MUTED = "#7A6A96"
    GREEN_ACCENT = "#22A06B"
    PINK_DANGER = "#D95D78"
    NAV_ACTIVE = "#A57BE0"

    def __init__(self):
        ctk.set_appearance_mode("light")
        theme_path = Path(__file__).resolve().parents[1] / "purple_theme.json"
        if theme_path.exists():
            ctk.set_default_color_theme(str(theme_path))
        super().__init__()

        self.title("MagerLess | Study Space")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = min(1320, screen_width - 40)
        window_height = min(860, screen_height - 80)
        position_x = max(0, (screen_width - window_width) // 2)
        position_y = max(0, (screen_height - window_height) // 2)
        self.geometry(
            f"{window_width}x{window_height}+{position_x}+{position_y}"
        )
        self.minsize(min(900, window_width), min(600, window_height))
        self.configure(fg_color=self.BG_MAIN)
        self.bind("<FocusOut>", self._on_focus_lost)
        self.bind("<FocusIn>", self._on_focus_returned)

        self.dm = DataManager()
        self.chatbot = StudyChatbot()
        self.accounts = AccountManager(self.dm)
        self.community = CommunityManager(self.dm)
        self.question_api = QuestionAPI()                              
        self.ai_generator = AIQuestionGenerator()                  
        self._quiz_loading = False                                             
        self.focus_session = None
        self.focus_validation = None
        self.focus_subject = None
        self.focus_goal_text = "Memahami konsep inti dan latihan soal."
        self.focus_target_minutes = 25
        self.selected_track = MUSIC_TRACKS[0] if MUSIC_TRACKS else "Lo-fi Beats"
        self.ambient_volume = 0.65

        self.quiz_questions = []
        self.quiz_index = 0
        self.quiz_score = 0
        self.quiz_subject = None
        self.flashcard_items = []
        self.flashcard_index = 0
        self.music_dir = Path(__file__).resolve().parents[1] / "assets" / "music"
        self.music_tracks = self._discover_music_tracks()
        if self.music_tracks and self.selected_track not in self.music_tracks:
            self.selected_track = next(iter(self.music_tracks))
        self.music_status_text = ("Pemutar musik siap." if self.music_tracks else
                                  "Belum ada file MP3 di magerless_app/assets/music.")
        self.music_initialized = False
        self.music_is_playing = False
        self.focus_was_interrupted = False
        self.quiz_difficulty = "easy"
        self.quiz_amount = 5
        self.quiz_diff_buttons = {}
        self._quiz_locked = False

                                                                                 
        self.selected_post_id = None
        self.community_filter_tag = "Semua"
        self.community_search_query = ""
        self.community_sort_order = "Terbaru"
        self.community_reply_quote = None
        self.liked_items = set()

        self.running = False
        self.start_time = None
        self.elapsed = 0
        self.timer_job = None
        self.active_nav = "home"
        self.nav_buttons = {}
        self._image_refs = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.show_login()

                                                                               
                                                                        
                                                                               

    def _load_clean_cat_pil(self):
                                                                                        
        asset = Path(__file__).resolve().parents[1] / "assets" / "study_cat.png"
        if not asset.exists():
            return None
        img = Image.open(asset).convert("RGBA")
        extrema = img.getextrema()
        if extrema[3][0] == 255:
            datas = img.getdata()
            new_data = []
            for r, g, b, a in datas:
                if r > 246 and g > 246 and b > 246:
                    new_data.append((255, 255, 255, 0))
                else:
                    new_data.append((r, g, b, a))
            img.putdata(new_data)
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
        return img

    def _cat_image(self, size=(260, 175)):
        pil_img = self._load_clean_cat_pil()
        if pil_img is None:
            return None
        resized = pil_img.resize(size, Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=resized, dark_image=resized, size=size)
        self._image_refs.append(ctk_img)
        return ctk_img

    def _load_mascot_pil(self, filename="quiz_mascot.png"):
                                                                                    
                                                                        
                                                     
        asset = Path(__file__).resolve().parents[1] / "assets" / filename
        if not asset.exists():
            return None
        img = Image.open(asset).convert("RGBA")
        if img.getextrema()[3][0] == 255:
            w, h = img.size
            for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                px = img.getpixel(xy)
                if px[3] > 0 and min(px[:3]) > 235:
                    ImageDraw.floodfill(img, xy, (255, 255, 255, 0), thresh=24)
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
        return img

    def _mascot_image(self, width=290):
        pil_img = self._load_mascot_pil()
        if pil_img is None:
            return None
        ratio = pil_img.height / max(1, pil_img.width)
        size = (width, int(width * ratio))
        resized = pil_img.resize(size, Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=resized, dark_image=resized, size=size)
        self._image_refs.append(ctk_img)
        return ctk_img

    def _render_ring_image(self, diameter, thickness, progress, bg_hex, track_hex, fill_hex, show_knob=False):
                                                                                                     
        scale = 4
        S = diameter * scale
        T = thickness * scale
        pad = T // 2 + 8 * scale

        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        bbox = [pad, pad, S - pad, S - pad]
        draw.arc(bbox, start=0, end=360, fill=track_hex, width=T)

        clamped = max(0.0, min(1.0, float(progress)))
        if clamped > 0.001:
            extent = 360.0 * clamped
            start_angle = -90.0
            end_angle = -90.0 + extent
            draw.arc(bbox, start=start_angle, end=end_angle, fill=fill_hex, width=T)

            cx, cy = S / 2.0, S / 2.0
            radius = (S - 2 * pad) / 2.0
            cap_r = T / 2.0

            for ang_deg in (start_angle, end_angle):
                rad = math.radians(ang_deg)
                px = cx + radius * math.cos(rad)
                py = cy + radius * math.sin(rad)
                draw.ellipse([px - cap_r, py - cap_r, px + cap_r, py + cap_r], fill=fill_hex)

            if show_knob:
                rad = math.radians(end_angle)
                px = cx + radius * math.cos(rad)
                py = cy + radius * math.sin(rad)
                knob_r = T * 0.72
                draw.ellipse([px - knob_r, py - knob_r, px + knob_r, py + knob_r], fill=fill_hex)

        final_img = img.resize((diameter, diameter), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final_img, dark_image=final_img, size=(diameter, diameter))
        self._image_refs.append(ctk_img)
        return ctk_img

                                                                               
                                    
                                                                               

    def clear_auth(self):
        if hasattr(self, "auth_frame") and self.auth_frame.winfo_exists():
            self.auth_frame.destroy()

        self.auth_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=28,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        self.auth_frame.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            relwidth=0.46,
            relheight=0.90
        )

    def show_login(self):
        self.clear_auth()

        cat = self._cat_image((150, 100))
        if cat:
            ctk.CTkLabel(self.auth_frame, text="", image=cat).pack(pady=(28, 4))

        ctk.CTkLabel(
            self.auth_frame,
            text="MagerLess",
            font=("Segoe UI", 32, "bold"),
            text_color=self.TEXT_DARK
        ).pack(pady=(4, 2))

        ctk.CTkLabel(
            self.auth_frame,
            text="Study More, Unlock More.",
            font=("Segoe UI", 14),
            text_color=self.TEXT_MUTED
        ).pack(pady=(0, 22))

        self.username_entry = ctk.CTkEntry(
            self.auth_frame,
            placeholder_text="Username",
            width=310,
            height=44,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_color="#D7C4FA",
            text_color=self.TEXT_DARK
        )
        self.username_entry.pack(pady=8)

        self.password_entry = ctk.CTkEntry(
            self.auth_frame,
            placeholder_text="Password",
            show="*",
            width=310,
            height=44,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_color="#D7C4FA",
            text_color=self.TEXT_DARK
        )
        self.password_entry.pack(pady=8)
        self.password_entry.bind("<Return>", lambda e: self.login_user())

        self.auth_message = ctk.CTkLabel(
            self.auth_frame,
            text="",
            text_color=self.PINK_DANGER,
            font=("Segoe UI", 12)
        )
        self.auth_message.pack(pady=4)

        ctk.CTkButton(
            self.auth_frame,
            text="Login",
            width=310,
            height=44,
            corner_radius=22,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            font=("Segoe UI", 14, "bold"),
            command=self.login_user
        ).pack(pady=10)

        ctk.CTkLabel(
            self.auth_frame,
            text="Belum punya akun?",
            text_color=self.TEXT_MUTED,
            font=("Segoe UI", 12)
        ).pack(pady=(10, 4))

        ctk.CTkButton(
            self.auth_frame,
            text="Create Account",
            width=200,
            height=36,
            corner_radius=18,
            fg_color=self.BG_PILL,
            hover_color="#DFD0FF",
            text_color=self.PURPLE_DARK,
            font=("Segoe UI", 13, "bold"),
            command=self.show_register
        ).pack()

    def login_user(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        user = self.accounts.login(username, password)
        if not user:
            self.auth_message.configure(text="Username atau password salah.")
            return

        profile = user.get_profile()
        if not profile["education_level"] or not profile["subjects"]:
            self.show_profile()
        else:
            self.open_dashboard()

    def show_register(self):
        self.clear_auth()

        ctk.CTkLabel(
            self.auth_frame,
            text="Create Account",
            font=("Segoe UI", 28, "bold"),
            text_color=self.TEXT_DARK
        ).pack(pady=(40, 20))

        self.register_username = ctk.CTkEntry(
            self.auth_frame,
            placeholder_text="Username",
            width=310,
            height=44,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_color="#D7C4FA"
        )
        self.register_username.pack(pady=8)

        self.register_password = ctk.CTkEntry(
            self.auth_frame,
            placeholder_text="Password",
            show="*",
            width=310,
            height=44,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_color="#D7C4FA"
        )
        self.register_password.pack(pady=8)

        self.register_confirm = ctk.CTkEntry(
            self.auth_frame,
            placeholder_text="Confirm Password",
            show="*",
            width=310,
            height=44,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_color="#D7C4FA"
        )
        self.register_confirm.pack(pady=8)

        self.register_message = ctk.CTkLabel(
            self.auth_frame,
            text="",
            text_color=self.PINK_DANGER,
            font=("Segoe UI", 12)
        )
        self.register_message.pack(pady=4)

        ctk.CTkButton(
            self.auth_frame,
            text="Create Account",
            width=310,
            height=44,
            corner_radius=22,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            font=("Segoe UI", 14, "bold"),
            command=self.register_user
        ).pack(pady=12)

        ctk.CTkButton(
            self.auth_frame,
            text="← Back to Login",
            fg_color="transparent",
            text_color=self.PURPLE_PRIMARY,
            hover_color=self.BG_PILL,
            command=self.show_login
        ).pack(pady=4)

    def register_user(self):
        username = self.register_username.get().strip()
        password = self.register_password.get()
        confirm = self.register_confirm.get()

        if password != confirm:
            self.register_message.configure(text="Password tidak cocok.")
            return

        try:
            self.accounts.register(username, password)
            self.accounts.login(username, password)
            self.show_profile()
        except ValueError as error:
            self.register_message.configure(text=str(error))

    def show_profile(self):
        self.clear_auth()
        user = self.accounts.current_user

        ctk.CTkLabel(
            self.auth_frame,
            text="Your Profile",
            font=("Segoe UI", 28, "bold"),
            text_color=self.TEXT_DARK
        ).pack(pady=(28, 6))

        ctk.CTkLabel(
            self.auth_frame,
            text=f"Welcome, {user.username}!",
            font=("Segoe UI", 14),
            text_color=self.TEXT_MUTED
        ).pack(pady=(0, 14))

        form = ctk.CTkFrame(
            self.auth_frame,
            fg_color="#FAF7FF",
            corner_radius=20,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        form.pack(fill="x", padx=55, pady=8)

        ctk.CTkLabel(
            form,
            text="Education Level",
            font=("Segoe UI", 13, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=22, pady=(18, 6))

        self.education_option = ctk.CTkOptionMenu(
            form,
            values=["SMP", "SMA / SMK", "Perguruan Tinggi", "Lainnya"],
            height=42,
            corner_radius=12,
            fg_color=self.PURPLE_PRIMARY,
            button_color=self.PURPLE_DARK,
            button_hover_color="#5736AE",
            text_color="#FFFFFF"
        )
        self.education_option.pack(fill="x", padx=22, pady=(0, 12))

        ctk.CTkLabel(
            form,
            text="Subjects",
            font=("Segoe UI", 13, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=22, pady=(6, 6))

        self.subject_entry = ctk.CTkEntry(
            form,
            placeholder_text="Contoh: Object-Oriented Programming, Database, AI",
            height=42,
            corner_radius=12,
            fg_color="#FFFFFF",
            text_color=self.TEXT_DARK,
            border_color="#CDB8F3"
        )
        self.subject_entry.pack(fill="x", padx=22, pady=(0, 10))

        profile = user.get_profile()
        if profile["education_level"]:
            self.education_option.set(profile["education_level"])
        if profile["subjects"]:
            self.subject_entry.insert(0, ", ".join(profile["subjects"]))

        self.profile_message = ctk.CTkLabel(
            form,
            text="Pisahkan mata pelajaran menggunakan koma.",
            text_color=self.TEXT_MUTED,
            font=("Segoe UI", 12)
        )
        self.profile_message.pack(anchor="w", padx=22, pady=(0, 10))

        ctk.CTkButton(
            form,
            text="Save Profile",
            height=44,
            corner_radius=22,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF",
            font=("Segoe UI", 14, "bold"),
            command=self.save_profile
        ).pack(fill="x", padx=22, pady=(4, 20))

    def save_profile(self):
        education = self.education_option.get()
        subjects = [s.strip() for s in self.subject_entry.get().split(",") if s.strip()]
        if not subjects:
            self.profile_message.configure(
                text="Masukkan minimal satu mata pelajaran.",
                text_color=self.PINK_DANGER
            )
            return
        try:
            self.accounts.update_profile(education, subjects)
            self.open_dashboard()
        except ValueError as error:
            self.profile_message.configure(text=str(error), text_color=self.PINK_DANGER)

                                                                               
                                              
                                                                               

    def open_dashboard(self):
        if hasattr(self, "auth_frame") and self.auth_frame.winfo_exists():
            self.auth_frame.destroy()

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_content()
        self.show_dashboard()

    def create_sidebar(self):
                                                                                           
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.destroy()

        self.sidebar = ctk.CTkFrame(
            self, width=245, corner_radius=0, fg_color=self.BG_SIDEBAR
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
                                                                                          
        self.sidebar.grid_rowconfigure(2, weight=1)

        brand_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_box.grid(row=0, column=0, sticky="ew", padx=8, pady=(12, 5))

        cat_brand = self._cat_image((96, 64))
        if cat_brand:
            ctk.CTkLabel(brand_box, text="", image=cat_brand).pack(pady=(0, 1))
        else:
            ctk.CTkLabel(
                brand_box, text="📖", font=("Segoe UI", 28),
                text_color=self.PURPLE_PRIMARY
            ).pack()

        ctk.CTkLabel(
            brand_box, text="MagerLess", font=("Segoe UI", 24, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(pady=(1, 0))
        ctk.CTkLabel(
            brand_box, text="Study Smart, Less Stress ♥",
            font=("Segoe UI", 10), text_color=self.TEXT_DARK
        ).pack()

        nav_container = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", height=430,
            scrollbar_button_color="#D7C4FA",
            scrollbar_button_hover_color=self.PURPLE_PRIMARY
        )
        nav_container.grid(row=1, column=0, sticky="ew", padx=10, pady=(5, 2))

        menus = [
            ("home", "🏠   Home", self.show_dashboard),
            ("community", "👥   Community", self.show_community),
            ("notes", "📄   Notes", self.show_quick_notes),
            ("flashcard", "🃏   Flashcards", self.show_flashcard),
            ("quiz", "✏️Quiz", self.show_quiz),
            ("checklist", "✅   Checklist", self.show_checklist),
            ("progress", "📊   Progress", self.show_progress),
            ("chat", "✨   AI Companion", self.show_chat),
            ("settings", "⚙️   Settings", self.show_profile_page),
        ]

        self.nav_buttons = {}
        for key, label, command in menus:
            btn = ctk.CTkButton(
                nav_container, text=label, height=40, corner_radius=14,
                anchor="w", fg_color="transparent", hover_color="#E4D7FF",
                text_color=self.TEXT_DARK, font=("Segoe UI", 13, "bold"),
                command=lambda k=key, act=command: self._guarded_navigation(act, k)
            )
            btn.pack(fill="x", padx=3, pady=2)
            self.nav_buttons[key] = btn

                                                                                    
        motivation_area = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        motivation_area.grid(row=2, column=0, sticky="nsew", padx=14, pady=(4, 8))

        quote_card = ctk.CTkFrame(
            motivation_area, fg_color="#EADFFF", corner_radius=18,
            border_width=1, border_color=self.BORDER_SOFT
        )
        quote_card.pack(side="bottom", fill="x", pady=(0, 2))

        quote_content = ctk.CTkFrame(quote_card, fg_color="transparent")
        quote_content.pack(fill="x", padx=10, pady=10)
        cat_motivation = self._cat_image((82, 76))
        if cat_motivation:
            ctk.CTkLabel(
                quote_content, text="", image=cat_motivation
            ).pack(side="left", padx=(0, 8))

        quote_text = ctk.CTkFrame(quote_content, fg_color="transparent")
        quote_text.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(
            quote_text, text="Daily Motivation ✨", anchor="w",
            font=("Segoe UI", 12, "bold"), text_color=self.PURPLE_DARK
        ).pack(fill="x", pady=(5, 4))
        ctk.CTkLabel(
            quote_text,
            text="Small steps still move you forward. Keep going! ♥",
            anchor="w", justify="left", wraplength=112,
            font=("Segoe UI", 10), text_color=self.TEXT_DARK
        ).pack(fill="x")

        ctk.CTkButton(
            self.sidebar, text="🚪  Logout", height=42, corner_radius=14,
            fg_color="#F8E7EF", hover_color="#F2C9D9",
            text_color="#A83F60", font=("Segoe UI", 13, "bold"),
            command=self.logout_user
        ).grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 12))

        self._highlight_nav("home")

    def _highlight_nav(self, active_key):
        self.active_nav = active_key
        for key, btn in self.nav_buttons.items():
            if btn.winfo_exists():
                if key == active_key:
                    btn.configure(
                        fg_color=self.NAV_ACTIVE,
                        hover_color=self.NAV_ACTIVE,
                        text_color="#FFFFFF"
                    )
                else:
                    btn.configure(
                        fg_color="transparent",
                        hover_color="#E4D7FF",
                        text_color=self.TEXT_DARK
                    )

    def _guarded_navigation(self, action, nav_key=None):
        if (self.focus_session and self.focus_session.status == "Active"
                and action not in (self.show_focus,)):
            messagebox.showwarning(
                "Focus Mode aktif",
                "Selesaikan atau akhiri sesi Focus Mode terlebih dahulu. "
                "Navigasi dikunci agar timer tidak berjalan tanpa aktivitas belajar."
            )
            return
        if nav_key:
            self._highlight_nav(nav_key)
        action()

    def create_content(self):
        if hasattr(self, "content") and self.content.winfo_exists():
            self.content.destroy()

        self.content = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=self.BG_MAIN
        )
        self.content.grid(row=0, column=1, sticky="nsew")

    def clear_content(self):
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None

        self._image_refs.clear()
        for widget in self.content.winfo_children():
            widget.destroy()

    def _enter_fullscreen_focus(self):
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid_remove()
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

    def _exit_fullscreen_focus(self):
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav("home")
        self.show_dashboard()

                                                                               
               
                                                                               

    def show_dashboard(self):
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav("home")
        self.clear_content()

        stats, unlock = self._get_user_stats()
        total_minutes = stats.get_total_minutes()
        hours = total_minutes // 60
        mins = total_minutes % 60
        summary = ProgressManager(total_minutes).get_summary()
        user = self.accounts.current_user

        scroll = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent"
        )
        scroll.pack(fill="both", expand=True, padx=28, pady=18)

                                                      
        top_bar = ctk.CTkFrame(scroll, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 4))

        right_icons = ctk.CTkFrame(top_bar, fg_color="transparent")
        right_icons.pack(side="right")

        ctk.CTkButton(
            right_icons,
            text="🔔",
            width=38,
            height=38,
            corner_radius=19,
            fg_color=self.BG_CARD,
            hover_color=self.BG_PILL,
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 14),
            command=self.show_progress
        ).pack(side="left", padx=6)

        initial = (user.username[0].upper() if user and user.username else "A")
        ctk.CTkButton(
            right_icons,
            text=f"  {initial}   ⌄",
            width=68,
            height=38,
            corner_radius=19,
            fg_color="#D8C4FF",
            hover_color="#C7AEFF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 13, "bold"),
            command=lambda: self._guarded_navigation(self.show_profile_page, "settings")
        ).pack(side="left", padx=(2, 0))

                                                              
        hero = ctk.CTkFrame(scroll, fg_color="transparent")
        hero.pack(fill="x", pady=(0, 16))

        hour_now = time.localtime().tm_hour
        if hour_now < 12:
            greet = "Good morning"
        elif hour_now < 18:
            greet = "Good afternoon"
        else:
            greet = "Good evening"

        hero_left = ctk.CTkFrame(hero, fg_color="transparent")
        hero_left.pack(side="left", fill="both", expand=True, pady=(6, 0))

        ctk.CTkLabel(
            hero_left,
            text=f"{greet},\n{user.username}! 👋",
            font=("Segoe UI", 36, "bold"),
            text_color=self.TEXT_DARK,
            justify="left"
        ).pack(anchor="w")

        ctk.CTkLabel(
            hero_left,
            text="Keep going, you're doing great!",
            font=("Segoe UI", 15),
            text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(6, 0))

        cat_hero = self._cat_image((260, 172))
        if cat_hero:
            hero_cat_box = ctk.CTkFrame(hero, fg_color="#EAE0FF", corner_radius=26)
            hero_cat_box.pack(side="right", padx=(10, 0))
            ctk.CTkLabel(hero_cat_box, text="", image=cat_hero).pack(padx=18, pady=8)

                                                              
        row_stats = ctk.CTkFrame(scroll, fg_color="transparent")
        row_stats.pack(fill="x", pady=(4, 18))
        row_stats.grid_columnconfigure(0, weight=5)
        row_stats.grid_columnconfigure(1, weight=4)

        progress_card = ctk.CTkFrame(
            row_stats,
            fg_color=self.BG_CARD,
            corner_radius=24,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        progress_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        p_top = ctk.CTkFrame(progress_card, fg_color="transparent")
        p_top.pack(fill="x", padx=24, pady=(20, 6))

        ctk.CTkLabel(
            p_top,
            text="📊  My Study Progress",
            font=("Segoe UI", 16, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

        ctk.CTkLabel(
            p_top,
            text=f"  {summary['level']} ⌄  ",
            fg_color=self.BG_SOFT,
            corner_radius=12,
            text_color=self.TEXT_MUTED,
            font=("Segoe UI", 12, "bold"),
            height=28
        ).pack(side="right")

        p_body = ctk.CTkFrame(progress_card, fg_color="transparent")
        p_body.pack(fill="both", expand=True, padx=24, pady=(6, 22))

        p_left = ctk.CTkFrame(p_body, fg_color="transparent")
        p_left.pack(side="left", fill="y", expand=True)

        ctk.CTkLabel(
            p_left,
            text=f"{hours}h {mins}m",
            font=("Segoe UI", 36, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", pady=(8, 6))

        ctk.CTkLabel(
            p_left,
            text=f"↑ +{stats.get_total_sessions()} sessions completed",
            font=("Segoe UI", 13, "bold"),
            text_color=self.GREEN_ACCENT
        ).pack(anchor="w")

        ctk.CTkFrame(p_body, width=1, fg_color=self.BORDER_SOFT).pack(side="left", fill="y", padx=16, pady=6)

        pct_val = summary["progress"]
        ring_img = self._render_ring_image(
            diameter=112,
            thickness=12,
            progress=pct_val / 100.0,
            bg_hex=self.BG_CARD,
            track_hex=self.PURPLE_TRACK,
            fill_hex=self.PURPLE_PRIMARY,
            show_knob=False
        )
        ring_box = ctk.CTkFrame(p_body, fg_color="transparent")
        ring_box.pack(side="right", padx=(4, 6))
        ring_lbl = ctk.CTkLabel(ring_box, text="", image=ring_img)
        ring_lbl.pack()
        ctk.CTkLabel(
            ring_box,
            text=f"{pct_val}%",
            font=("Segoe UI", 18, "bold"),
            text_color=self.TEXT_DARK,
            fg_color=self.BG_CARD
        ).place(relx=0.5, rely=0.5, anchor="center")

        unlock_card = ctk.CTkFrame(
            row_stats,
            fg_color=self.BG_CARD,
            corner_radius=24,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        unlock_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        ctk.CTkLabel(
            unlock_card,
            text="☆  Unlock Progress",
            font=("Segoe UI", 16, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24, pady=(20, 12))

        next_feature = "Flashcards"
        target_mins = 600
        for feat, req_mins in UNLOCK_THRESHOLDS.items():
            if not unlock.check_unlock(feat):
                next_feature = feat
                target_mins = max(1, req_mins)
                break
        else:
            if UNLOCK_THRESHOLDS:
                next_feature = list(UNLOCK_THRESHOLDS.keys())[-1]
                target_mins = max(1, list(UNLOCK_THRESHOLDS.values())[-1])

        u_meta = ctk.CTkFrame(unlock_card, fg_color="transparent")
        u_meta.pack(fill="x", padx=24)

        ctk.CTkLabel(
            u_meta,
            text=next_feature,
            font=("Segoe UI", 14, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

        cur_h, cur_m = total_minutes // 60, total_minutes % 60
        tar_h = target_mins // 60
        time_ratio_text = f"{cur_h}h {cur_m}m / {tar_h}h" if tar_h >= 1 else f"{total_minutes}m / {target_mins}m"
        ctk.CTkLabel(
            u_meta,
            text=time_ratio_text,
            font=("Segoe UI", 13, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="right")

        u_bar_row = ctk.CTkFrame(unlock_card, fg_color="transparent")
        u_bar_row.pack(fill="x", padx=24, pady=(10, 10))

        u_bar = ctk.CTkProgressBar(
            u_bar_row,
            height=10,
            corner_radius=6,
            progress_color=self.PURPLE_PRIMARY,
            fg_color=self.PURPLE_TRACK
        )
        u_bar.pack(side="left", fill="x", expand=True, padx=(0, 12))
        u_bar.set(min(1.0, total_minutes / target_mins))

        lock_icon = "🔓" if total_minutes >= target_mins else "🔒"
        ctk.CTkLabel(
            u_bar_row,
            text=lock_icon,
            width=36,
            height=36,
            corner_radius=18,
            fg_color=self.BG_PILL,
            text_color=self.PURPLE_PRIMARY,
            font=("Segoe UI", 14)
        ).pack(side="right")

        ctk.CTkLabel(
            unlock_card,
            text="✨  Keep studying to unlock!",
            font=("Segoe UI", 13),
            text_color=self.TEXT_MUTED
        ).pack(anchor="w", padx=24, pady=(0, 22))

                                                                           
        banner = ctk.CTkFrame(
            scroll,
            fg_color=self.PURPLE_PRIMARY,
            corner_radius=24
        )
        banner.pack(fill="x", pady=(4, 0))
        banner.grid_columnconfigure(0, weight=5)
        banner.grid_columnconfigure(1, weight=4)

        b_left = ctk.CTkFrame(banner, fg_color="transparent")
        b_left.grid(row=0, column=0, sticky="nsew", padx=28, pady=24)

        play_btn = ctk.CTkButton(
            b_left,
            text="▶",
            width=54,
            height=54,
            corner_radius=16,
            fg_color="#FFFFFF",
            hover_color="#F2EBFF",
            text_color=self.PURPLE_PRIMARY,
            font=("Segoe UI", 22, "bold"),
            command=self.show_focus
        )
        play_btn.pack(side="left", padx=(0, 18))

        b_left_text = ctk.CTkFrame(b_left, fg_color="transparent")
        b_left_text.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            b_left_text,
            text="Start Studying",
            font=("Segoe UI", 24, "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")

        ctk.CTkLabel(
            b_left_text,
            text="Let's focus and learn something new!",
            font=("Segoe UI", 13),
            text_color="#EAE0FF"
        ).pack(anchor="w", pady=(3, 0))

        ctk.CTkButton(
            b_left,
            text="›",
            width=38,
            height=38,
            corner_radius=19,
            fg_color="#6A3DB5",
            hover_color="#59309C",
            text_color="#FFFFFF",
            font=("Segoe UI", 19, "bold"),
            command=self.show_focus
        ).pack(side="right", padx=(8, 0))

        b_right = ctk.CTkFrame(banner, fg_color="#8958D4", corner_radius=20)
        b_right.grid(row=0, column=1, sticky="nsew", padx=(6, 18), pady=12)

        default_subj = user.subjects[0] if user.subjects else "Object-Oriented Programming"
        records = stats.get_session_history()
        last_subj = records[-1].subject if records else default_subj
        last_dur = records[-1].get_duration() if records else 25

        ctk.CTkLabel(
            b_right,
            text="Continue Learning",
            font=("Segoe UI", 16, "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w", padx=20, pady=(14, 2))

        ctk.CTkLabel(
            b_right,
            text=last_subj,
            font=("Segoe UI", 13),
            text_color="#F0E8FF"
        ).pack(anchor="w", padx=20)

        ctk.CTkLabel(
            b_right,
            text=f"🕒  {last_dur} min  •  Last session   📚",
            font=("Segoe UI", 12),
            text_color="#DFD2FA"
        ).pack(anchor="w", padx=20, pady=(6, 14))

                                                                               
                                                                              
                                                                               

    def _get_registered_users_count(self):
        try:
            users = self.dm.load_users()
            return max(1, len(users))
        except Exception:
            return 1

    def _load_all_community_posts(self):
                                                                          
        posts = []

                                                                        
                                                                  
        try:
            questions = self.community.view_questions()
        except (AttributeError, TypeError):
            questions = []

        try:
            shared_notes = self.community.view_shared_notes()
        except (AttributeError, TypeError):
            shared_notes = []

        for item in list(questions or []) + list(shared_notes or []):
            if isinstance(item, dict):
                post = dict(item)
            elif hasattr(item, "to_dict") and callable(item.to_dict):
                post = item.to_dict()
            else:
                continue

            post.setdefault("answers", [])
            post.setdefault("likes", 0)
            post.setdefault("post_type", "note" if "image_path" in post else "question")
            posts.append(post)

        return posts

    def _create_community_post(self, title, tag, content):
                                                                   
        question = self.community.ask_question(
            self.accounts.current_user, title, tag, content
        )
        if hasattr(question, "to_dict"):
            post = question.to_dict()
        elif isinstance(question, dict):
            post = dict(question)
        else:
            post = {
                "post_id": getattr(question, "post_id", None),
                "author": getattr(question, "author", self.accounts.current_user.username),
                "title": title,
                "subject": tag,
                "content": content,
                "created_at": getattr(question, "created_at", ""),
                "answers": [],
            }
        post.setdefault("answers", [])
        post.setdefault("likes", 0)
        return post

    def _add_community_reply(self, post_id, payload):
                                                                                
                                                        
        try:
            normalized_id = int(post_id)
        except (TypeError, ValueError):
            normalized_id = post_id

        return self.community.answer_question(
            normalized_id, self.accounts.current_user, payload
        )

    def _get_filtered_posts(self):
                                                                
                                                                           
        posts = [
            p for p in self._load_all_community_posts()
            if p.get("post_type") != "note" and "image_path" not in p
        ]

        if self.community_filter_tag != "Semua":
            posts = [
                p for p in posts
                if (p.get("subject") or p.get("tag") or "Belajar") == self.community_filter_tag
            ]

        query = (self.community_search_query or "").strip().lower()
        if query:
            posts = [
                p for p in posts
                if query in str(p.get("content", "")).lower()
                or query in str(p.get("title", "")).lower()
                or query in str(p.get("author", "")).lower()
                or query in str(p.get("subject") or p.get("tag") or "").lower()
            ]

                                                                                      
                                                                            
        posts.sort(key=lambda p: str(p.get("created_at", "")), reverse=True)
        return posts

    def show_community(self):
                                                                                 
                                                                               
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav("community")
        self.clear_content()

        posts = self._get_filtered_posts()
        valid_ids = {p.get("post_id") for p in posts}
        if self.selected_post_id not in valid_ids:
            self.selected_post_id = None
            self.community_reply_quote = None

        root = ctk.CTkFrame(self.content, fg_color=self.BG_MAIN)
        root.pack(fill="both", expand=True, padx=24, pady=18)

                          
        header = ctk.CTkFrame(
            root, fg_color=self.BG_CARD, corner_radius=22,
            border_width=1, border_color=self.BORDER_SOFT
        )
        header.pack(fill="x", pady=(0, 12))

        head_left = ctk.CTkFrame(header, fg_color="transparent")
        head_left.pack(side="left", fill="x", expand=True, padx=20, pady=16)

        ctk.CTkLabel(
            head_left, text="👥  Study Community",
            font=("Segoe UI", 23, "bold"), text_color=self.TEXT_DARK
        ).pack(anchor="w")
        ctk.CTkLabel(
            head_left,
            text=f"{self._get_registered_users_count()} anggota  •  "
                 f"{len(self._load_all_community_posts())} postingan",
            font=("Segoe UI", 12), text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(3, 0))

        ctk.CTkButton(
            header, text="+  Buat Postingan", height=40, corner_radius=20,
            fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF", font=("Segoe UI", 12, "bold"),
            command=self._open_new_post_modal
        ).pack(side="right", padx=18, pady=16)

                                      
        toolbar = ctk.CTkFrame(root, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))

        search_box = ctk.CTkFrame(
            toolbar, fg_color=self.BG_CARD, corner_radius=16,
            border_width=1, border_color=self.BORDER_SOFT, height=40
        )
        search_box.pack(side="left", fill="x", expand=True, padx=(0, 10))
        search_box.pack_propagate(False)

        ctk.CTkLabel(
            search_box, text="🔍", font=("Segoe UI", 13),
            text_color=self.TEXT_MUTED
        ).pack(side="left", padx=(12, 6))

        self.comm_search_entry = ctk.CTkEntry(
            search_box, placeholder_text="Cari pertanyaan atau topik...",
            fg_color="transparent", border_width=0,
            text_color=self.TEXT_DARK, font=("Segoe UI", 12)
        )
        self.comm_search_entry.pack(side="left", fill="both", expand=True, padx=(0, 10))
        if self.community_search_query:
            self.comm_search_entry.insert(0, self.community_search_query)
        self.comm_search_entry.bind("<KeyRelease>", self._on_community_search)

        filter_opt = ctk.CTkOptionMenu(
            toolbar, values=["Semua", "Belajar", "Coding", "Matematika"],
            width=135, height=40, corner_radius=14,
            fg_color=self.BG_CARD, button_color="#DFD0FF",
            button_hover_color="#CBB4F3", text_color=self.TEXT_DARK,
            font=("Segoe UI", 12, "bold"),
            command=self._set_community_filter
        )
        filter_opt.set(self.community_filter_tag)
        filter_opt.pack(side="right")

        ctk.CTkLabel(
            root,
            text="Diskusi terbaru",
            font=("Segoe UI", 15, "bold"), text_color=self.TEXT_DARK
        ).pack(anchor="w", pady=(2, 8))

                                                                            
        self.post_feed = ctk.CTkScrollableFrame(
            root, fg_color="transparent",
            scrollbar_button_color="#DFD2FA",
            scrollbar_button_hover_color="#C9B3F5"
        )
        self.post_feed.pack(fill="both", expand=True)

        if not posts:
            empty = ctk.CTkFrame(
                self.post_feed, fg_color=self.BG_CARD, corner_radius=22,
                border_width=1, border_color=self.BORDER_SOFT
            )
            empty.pack(fill="x", padx=4, pady=24)
            ctk.CTkLabel(empty, text="💬", font=("Segoe UI", 38)).pack(pady=(28, 6))
            ctk.CTkLabel(
                empty, text="Belum ada postingan di komunitas",
                font=("Segoe UI", 17, "bold"), text_color=self.TEXT_DARK
            ).pack()
            ctk.CTkLabel(
                empty, text="Jadilah yang pertama bertanya atau berbagi sesuatu!",
                font=("Segoe UI", 12), text_color=self.TEXT_MUTED
            ).pack(pady=(5, 18))
            ctk.CTkButton(
                empty, text="+  Buat Postingan Pertama", height=38,
                corner_radius=19, fg_color=self.PURPLE_PRIMARY,
                hover_color=self.PURPLE_DARK,
                command=self._open_new_post_modal
            ).pack(pady=(0, 24))
            return

        for post in posts:
            pid = post.get("post_id", "")
            author = post.get("author", "User")
            created_at = post.get("created_at", "")
            body = post.get("content") or post.get("title", "")
            tag = post.get("subject") or post.get("tag") or "Belajar"
            answers = list(post.get("answers") or post.get("replies") or [])
            expanded = (pid == self.selected_post_id)

            card = ctk.CTkFrame(
                self.post_feed, fg_color=self.BG_CARD, corner_radius=20,
                border_width=1, border_color=self.BORDER_SOFT
            )
            card.pack(fill="x", padx=4, pady=7)

            author_row = ctk.CTkFrame(card, fg_color="transparent")
            author_row.pack(fill="x", padx=18, pady=(15, 8))

            ctk.CTkLabel(
                author_row, text=(author[:1].upper() if author else "U"),
                width=38, height=38, corner_radius=19,
                fg_color="#E6D9FF", text_color=self.PURPLE_DARK,
                font=("Segoe UI", 14, "bold")
            ).pack(side="left", padx=(0, 10))

            author_info = ctk.CTkFrame(author_row, fg_color="transparent")
            author_info.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                author_info, text=author, font=("Segoe UI", 13, "bold"),
                text_color=self.TEXT_DARK
            ).pack(anchor="w")
            ctk.CTkLabel(
                author_info, text=created_at, font=("Segoe UI", 10),
                text_color=self.TEXT_MUTED
            ).pack(anchor="w", pady=(1, 0))

            ctk.CTkLabel(
                author_row, text=f"📖 {tag}", height=26,
                corner_radius=13, fg_color="#F1E9FF",
                text_color=self.PURPLE_PRIMARY,
                font=("Segoe UI", 10, "bold")
            ).pack(side="right")

            bubble = ctk.CTkFrame(card, fg_color="#F7F3FF", corner_radius=16)
            bubble.pack(fill="x", padx=18, pady=(0, 9))
            ctk.CTkLabel(
                bubble, text=body, font=("Segoe UI", 13),
                text_color=self.TEXT_DARK, wraplength=850,
                justify="left", anchor="w"
            ).pack(fill="x", padx=16, pady=13)

            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(fill="x", padx=18, pady=(0, 10))

            liked = pid in self.liked_items
            likes = post.get("likes", 0) + (1 if liked else 0)
            ctk.CTkButton(
                actions, text=f"❤️ {likes}" if likes else "🤍 Suka",
                width=76, height=28, corner_radius=14,
                fg_color="#FCE8EE" if liked else "#F5F0FF",
                hover_color="#FAD6E1",
                text_color=self.PINK_DANGER if liked else self.TEXT_MUTED,
                font=("Segoe UI", 11, "bold"),
                command=lambda item_id=pid: self._toggle_like(item_id)
            ).pack(side="left")

            ctk.CTkButton(
                actions,
                text=f"💬  Tinggalkan komentar  ·  {len(answers)}",
                height=28, corner_radius=14,
                fg_color="#F1E9FF" if expanded else "transparent",
                hover_color="#EDE3FF", text_color=self.PURPLE_PRIMARY,
                font=("Segoe UI", 11, "bold"),
                command=lambda target=pid: self._toggle_post_comments(target)
            ).pack(side="left", padx=(8, 0))

                                                                      
            current_user = self.accounts.current_user
            is_owner = (
                current_user is not None
                and str(post.get("user_id")) == str(current_user.user_id)
            )
            post_type = "note" if "image_path" in post else "question"
            if is_owner:
                ctk.CTkButton(
                    actions,
                    text="🗑 Hapus",
                    width=82,
                    height=28,
                    corner_radius=14,
                    fg_color="#D9534F",
                    hover_color="#B93D39",
                    text_color="#FFFFFF",
                    font=("Segoe UI", 11, "bold"),
                    command=lambda item_id=pid, kind=post_type: self._delete_community_post(item_id, kind)
                ).pack(side="right")
                                                                
                                                                                
            if expanded:
                ctk.CTkFrame(
                    card, height=1, fg_color=self.BORDER_SOFT
                ).pack(fill="x", padx=18, pady=(2, 8))

                comments_head = ctk.CTkFrame(card, fg_color="transparent")
                comments_head.pack(fill="x", padx=20, pady=(0, 5))
                ctk.CTkLabel(
                    comments_head, text="💬  Diskusi",
                    font=("Segoe UI", 12, "bold"), text_color=self.TEXT_DARK
                ).pack(side="left")
                sort_opt = ctk.CTkOptionMenu(
                    comments_head, values=["Terbaru", "Terlama"],
                    width=105, height=26, corner_radius=13,
                    fg_color="#F3ECFF", button_color="#E3D4FF",
                    text_color=self.TEXT_DARK, font=("Segoe UI", 10),
                    command=self._change_comment_sort
                )
                sort_opt.set(self.community_sort_order)
                sort_opt.pack(side="right")

                ordered_answers = answers if self.community_sort_order == "Terbaru" else list(reversed(answers))
                if not ordered_answers:
                    ctk.CTkLabel(
                        card,
                        text="Belum ada komentar. Yuk, mulai diskusinya! ✨",
                        font=("Segoe UI", 11), text_color=self.TEXT_MUTED
                    ).pack(anchor="w", padx=22, pady=(8, 12))

                for idx, answer in enumerate(ordered_answers):
                    ans_author = answer.get("author", "User")
                    ans_time = answer.get("created_at", "")
                    raw = answer.get("content", "")
                    clean = raw
                    quote = None
                    if raw.startswith("[REPLY:") and "]\n" in raw:
                        head, clean = raw.split("]\n", 1)
                        head = head[len("[REPLY:"):]
                        if "|" in head:
                            qa, qt = head.split("|", 1)
                            quote = (qa, qt)

                    comment_row = ctk.CTkFrame(card, fg_color="#FBF9FF", corner_radius=14)
                    comment_row.pack(fill="x", padx=28, pady=4)
                    ctk.CTkLabel(
                        comment_row,
                        text=(ans_author[:1].upper() if ans_author else "U"),
                        width=30, height=30, corner_radius=15,
                        fg_color="#E9DFFF", text_color=self.PURPLE_DARK,
                        font=("Segoe UI", 11, "bold")
                    ).pack(side="left", padx=(10, 8), pady=9)

                    comment_body = ctk.CTkFrame(comment_row, fg_color="transparent")
                    comment_body.pack(side="left", fill="x", expand=True, padx=(0, 10), pady=8)
                    ctk.CTkLabel(
                        comment_body, text=f"{ans_author}  ·  {ans_time}",
                        font=("Segoe UI", 10, "bold"), text_color=self.TEXT_MUTED
                    ).pack(anchor="w")
                    if quote:
                        ctk.CTkLabel(
                            comment_body, text=f"↪ Membalas {quote[0]}: {quote[1]}",
                            font=("Segoe UI", 10), text_color=self.PURPLE_PRIMARY,
                            wraplength=760, justify="left"
                        ).pack(anchor="w", pady=(3, 0))
                    ctk.CTkLabel(
                        comment_body, text=clean, font=("Segoe UI", 12),
                        text_color=self.TEXT_DARK, wraplength=800,
                        justify="left", anchor="w"
                    ).pack(anchor="w", pady=(3, 2))
                    ctk.CTkButton(
                        comment_body, text="↩ Balas", width=62, height=23,
                        corner_radius=12, fg_color="transparent",
                        hover_color="#EFE6FF", text_color=self.PURPLE_PRIMARY,
                        font=("Segoe UI", 10, "bold"),
                        command=lambda q={"author": ans_author, "text": clean}: self._focus_comment_input(q)
                    ).pack(anchor="w", pady=(2, 0))

                                                                              
                composer = ctk.CTkFrame(
                    card, fg_color="#FAF7FF", corner_radius=18,
                    border_width=1, border_color=self.BORDER_SOFT
                )
                composer.pack(fill="x", padx=20, pady=(9, 16))
                self.comm_comment_entry = ctk.CTkEntry(
                    composer, placeholder_text="Tinggalkan komentar...",
                    fg_color="transparent", border_width=0,
                    text_color=self.TEXT_DARK, font=("Segoe UI", 12)
                )
                self.comm_comment_entry.pack(side="left", fill="x", expand=True, padx=12, pady=8)
                self.comm_comment_entry.bind("<Return>", lambda e: self._submit_thread_comment())
                ctk.CTkButton(
                    composer, text="Kirim  ➤", width=88, height=32,
                    corner_radius=16, fg_color=self.PURPLE_PRIMARY,
                    hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
                    font=("Segoe UI", 11, "bold"),
                    command=self._submit_thread_comment
                ).pack(side="right", padx=7, pady=5)

    def _delete_community_post(self, post_id, post_type="question"):
                                                               
        current_user = self.accounts.current_user
        if current_user is None:
            messagebox.showerror("Gagal", "Silakan login terlebih dahulu.", parent=self)
            return

        if not messagebox.askyesno(
            "Hapus Postingan",
            "Yakin ingin menghapus postingan ini?\nKomentar dan balasannya juga akan ikut terhapus.",
            parent=self
        ):
            return

        try:
            normalized_id = int(post_id)
        except (TypeError, ValueError):
            normalized_id = post_id

        if post_type == "note":
            success = self.community.delete_shared_note(normalized_id, current_user)
        else:
            success = self.community.delete_question(normalized_id, current_user)

        if success:
            if self.selected_post_id == post_id or str(self.selected_post_id) == str(post_id):
                self.selected_post_id = None
                self.community_reply_quote = None
            self.show_community()
            messagebox.showinfo("Berhasil", "Postingan berhasil dihapus.", parent=self)
        else:
            messagebox.showerror(
                "Gagal menghapus",
                "Postingan tidak ditemukan atau kamu bukan pemiliknya.",
                parent=self
            )

    def _toggle_post_comments(self, post_id):
        if self.selected_post_id == post_id:
            self.selected_post_id = None
            self.community_reply_quote = None
        else:
            self.selected_post_id = post_id
            self.community_reply_quote = None
        self.show_community()

    def _on_community_search(self, event=None):
        if hasattr(self, "comm_search_entry") and self.comm_search_entry.winfo_exists():
            self.community_search_query = self.comm_search_entry.get().strip().lower()
            self.show_community()

    def _set_community_filter(self, tag):
        self.community_filter_tag = tag
        self.show_community()

    def _reset_community_filters(self):
        self.community_filter_tag = "Semua"
        self.community_search_query = ""
        self.show_community()

    def _render_post_cards(self, posts):
        if not hasattr(self, "post_list_scroll") or not self.post_list_scroll.winfo_exists():
            return
        for w in self.post_list_scroll.winfo_children():
            w.destroy()

        if not posts:
            empty_left = ctk.CTkFrame(self.post_list_scroll, fg_color="transparent")
            empty_left.pack(expand=True, pady=50, padx=12)
            ctk.CTkLabel(
                empty_left,
                text="📭",
                font=("Segoe UI", 30)
            ).pack(pady=(0, 6))
            ctk.CTkLabel(
                empty_left,
                text="Belum ada pertanyaan",
                font=("Segoe UI", 14, "bold"),
                text_color=self.TEXT_DARK
            ).pack()
            ctk.CTkLabel(
                empty_left,
                text="Klik '+ Buat Postingan Baru' di bawah untuk mulai bertanya ke komunitas.",
                font=("Segoe UI", 11),
                text_color=self.TEXT_MUTED,
                wraplength=240,
                justify="center"
            ).pack(pady=(4, 0))
            return

        for post in posts:
            pid = post.get("post_id", "")
            is_selected = (pid == self.selected_post_id)
            author = post.get("author", "User")
            created_at = post.get("created_at", "")
            body_text = post.get("content") or post.get("title", "")
            tag = post.get("subject") or post.get("tag") or "Belajar"
            answers_list = post.get("answers") or post.get("replies") or []
            answers_count = len(answers_list)
            likes_count = post.get("likes", 0) + (1 if pid in self.liked_items else 0)

            card = ctk.CTkFrame(
                self.post_list_scroll,
                fg_color="#EFE6FF" if is_selected else "#FFFFFF",
                corner_radius=18,
                border_width=2 if is_selected else 1,
                border_color=self.PURPLE_LIGHT if is_selected else self.BORDER_SOFT
            )
            card.pack(fill="x", pady=5, padx=2)

                                                     
            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(10, 4))

            initial = author[0].upper() if author else "U"
            av = ctk.CTkLabel(
                top,
                text=initial,
                width=26,
                height=26,
                corner_radius=13,
                fg_color="#D9C5FF",
                text_color=self.PURPLE_DARK,
                font=("Segoe UI", 12, "bold")
            )
            av.pack(side="left", padx=(0, 8))

            lbl_author = ctk.CTkLabel(
                top,
                text=author,
                font=("Segoe UI", 12, "bold"),
                text_color=self.TEXT_DARK
            )
            lbl_author.pack(side="left")

            lbl_time = ctk.CTkLabel(
                top,
                text=f"  •  {created_at}",
                font=("Segoe UI", 10),
                text_color=self.TEXT_MUTED
            )
            lbl_time.pack(side="left")

                            
            lbl_q = ctk.CTkLabel(
                card,
                text=body_text,
                font=("Segoe UI", 12, "bold"),
                text_color=self.TEXT_DARK,
                wraplength=255,
                justify="left"
            )
            lbl_q.pack(anchor="w", padx=12, pady=(2, 8))

                                                                        
            foot = ctk.CTkFrame(card, fg_color="transparent")
            foot.pack(fill="x", padx=12, pady=(0, 10))

            badge = ctk.CTkLabel(
                foot,
                text=f"  📖 {tag}  ",
                height=22,
                corner_radius=11,
                fg_color="#E5D7FF" if is_selected else "#F3ECFF",
                text_color=self.PURPLE_PRIMARY,
                font=("Segoe UI", 10, "bold")
            )
            badge.pack(side="left")

            stats_lbl = ctk.CTkLabel(
                foot,
                text=f"💬 {answers_count}    🤍 {likes_count}",
                font=("Segoe UI", 11, "bold"),
                text_color=self.TEXT_MUTED
            )
            stats_lbl.pack(side="right")

            for w in (card, top, av, lbl_author, lbl_time, lbl_q, foot, badge, stats_lbl):
                w.bind("<Button-1>", lambda e, target_id=pid: self._select_thread_post(target_id))

    def _select_thread_post(self, post_id):
        self.selected_post_id = post_id
        self.community_reply_quote = None
        self.show_community()

    def _open_new_post_modal(self):
                                                                                   
        modal = ctk.CTkToplevel(self)
        modal.title("Buat Postingan Baru")
        modal.geometry("460x360")
        modal.resizable(False, False)
        modal.configure(fg_color=self.BG_CARD)
        modal.transient(self)
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text="✨  Buat Pertanyaan Baru",
            font=("Segoe UI", 20, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24, pady=(20, 4))

        ctk.CTkLabel(
            modal,
            text="Pilih topik dan tuliskan pertanyaanmu agar pengguna lain bisa membantu.",
            font=("Segoe UI", 12),
            text_color=self.TEXT_MUTED,
            wraplength=410,
            justify="left"
        ).pack(anchor="w", padx=24, pady=(0, 12))

        tag_opt = ctk.CTkOptionMenu(
            modal,
            values=["Belajar", "Coding", "Matematika"],
            width=412,
            height=36,
            corner_radius=12,
            fg_color=self.BG_SOFT,
            button_color="#DFD0FF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 12, "bold")
        )
        tag_opt.set("Belajar")
        tag_opt.pack(padx=24, pady=(0, 10))

        q_box = ctk.CTkTextbox(
            modal,
            width=412,
            height=130,
            corner_radius=14,
            fg_color="#FAF7FF",
            border_width=1,
            border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 13),
            wrap="word"
        )
        q_box.pack(padx=24, pady=(0, 14))
        q_box.focus_set()

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack(fill="x", padx=24)

        ctk.CTkButton(
            btn_row,
            text="Batal",
            width=100,
            height=38,
            corner_radius=19,
            fg_color=self.BG_PILL,
            hover_color="#DECFFF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 12, "bold"),
            command=modal.destroy
        ).pack(side="left")

        def submit_new_post():
            content = q_box.get("1.0", "end").strip()
            if not content:
                messagebox.showwarning("Postingan kosong", "Tuliskan pertanyaan terlebih dahulu.", parent=modal)
                return
            try:
                created = self._create_community_post(content[:60], tag_opt.get(), content)
                self.selected_post_id = created.get("post_id")
                self.community_filter_tag = "Semua"
                modal.destroy()
                self.show_community()
            except ValueError as err:
                messagebox.showerror("Gagal membuat postingan", str(err), parent=modal)

        ctk.CTkButton(
            btn_row,
            text="Posting Pertanyaan",
            width=180,
            height=38,
            corner_radius=19,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=submit_new_post
        ).pack(side="right")

    def _render_selected_thread(self, post):
        if not hasattr(self, "thread_scroll") or not self.thread_scroll.winfo_exists():
            return
        for w in self.thread_scroll.winfo_children():
            w.destroy()

                                                                        
        if not post:
            empty = ctk.CTkFrame(self.thread_scroll, fg_color="transparent")
            empty.pack(expand=True, pady=95)
            ctk.CTkLabel(empty, text="💬", font=("Segoe UI", 40)).pack(pady=(0, 8))
            ctk.CTkLabel(
                empty,
                text="Belum ada diskusi di Study Community",
                font=("Segoe UI", 16, "bold"),
                text_color=self.TEXT_DARK
            ).pack()
            ctk.CTkLabel(
                empty,
                text="Buat pertanyaan pertama lewat tombol '+ Buat Postingan Baru' di panel kiri atau ketik langsung di bawah!",
                font=("Segoe UI", 12),
                text_color=self.TEXT_MUTED
            ).pack(pady=(4, 0))
            return

        pid = post.get("post_id", "")
        author = post.get("author", "User")
        created_at = post.get("created_at", "")
        question_text = post.get("content") or post.get("title", "")
        answers = list(post.get("answers") or post.get("replies") or [])
        if self.community_sort_order == "Terlama":
            answers = list(reversed(answers))

                                                           
        main_row = ctk.CTkFrame(self.thread_scroll, fg_color="transparent")
        main_row.pack(fill="x", padx=12, pady=(12, 8))

        av = ctk.CTkLabel(
            main_row,
            text=author[0].upper() if author else "U",
            width=46,
            height=46,
            corner_radius=23,
            fg_color="#E4D4FF",
            text_color=self.PURPLE_DARK,
            font=("Segoe UI", 18, "bold")
        )
        av.pack(side="left", anchor="n", padx=(0, 12))

        main_body = ctk.CTkFrame(main_row, fg_color="transparent")
        main_body.pack(side="left", fill="x", expand=True)

        meta = ctk.CTkFrame(main_body, fg_color="transparent")
        meta.pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(
            meta,
            text=author,
            font=("Segoe UI", 14, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

        ctk.CTkLabel(
            meta,
            text=f"  •  {created_at}",
            font=("Segoe UI", 11),
            text_color=self.TEXT_MUTED
        ).pack(side="left")

        q_bubble = ctk.CTkFrame(
            main_body,
            fg_color="#EFE6FF",
            corner_radius=18
        )
        q_bubble.pack(anchor="w", fill="x")

        ctk.CTkLabel(
            q_bubble,
            text=question_text,
            font=("Segoe UI", 14, "bold"),
            text_color=self.TEXT_DARK,
            wraplength=580,
            justify="left"
        ).pack(anchor="w", padx=16, pady=12)

                                                                               
        q_react = ctk.CTkFrame(main_body, fg_color="transparent")
        q_react.pack(anchor="w", pady=(6, 0))

        q_liked = pid in self.liked_items
        q_likes_num = post.get("likes", 0) + (1 if q_liked else 0)
        ctk.CTkButton(
            q_react,
            text=f"❤️ {q_likes_num}" if q_likes_num > 0 else "🤍 Suka",
            width=64,
            height=26,
            corner_radius=13,
            fg_color="#FCE8EE" if q_liked else "#F3ECFF",
            hover_color="#FAD6E1",
            text_color=self.PINK_DANGER if q_liked else self.TEXT_MUTED,
            font=("Segoe UI", 11, "bold"),
            command=lambda: self._toggle_like(pid)
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            q_react,
            text="↩  Tinggalkan komentar",
            height=26,
            corner_radius=13,
            fg_color="transparent",
            hover_color="#EFE6FF",
            text_color=self.PURPLE_PRIMARY,
            font=("Segoe UI", 11, "bold"),
            command=lambda: self._focus_comment_input(None)
        ).pack(side="left")

                                                           
        ctk.CTkFrame(self.thread_scroll, height=1, fg_color=self.BORDER_SOFT).pack(fill="x", padx=12, pady=(10, 10))

        count_bar = ctk.CTkFrame(self.thread_scroll, fg_color="transparent")
        count_bar.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(
            count_bar,
            text=f"{len(answers)} Komentar",
            font=("Segoe UI", 14, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

        sort_opt = ctk.CTkOptionMenu(
            count_bar,
            values=["Terbaru", "Terlama"],
            width=110,
            height=28,
            corner_radius=14,
            fg_color="#F3ECFF",
            button_color="#E3D4FF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 11, "bold"),
            command=self._change_comment_sort
        )
        sort_opt.set(self.community_sort_order)
        sort_opt.pack(side="right")

                                                       
        if not answers:
            ctk.CTkLabel(
                self.thread_scroll,
                text="Belum ada komentar untuk pertanyaan ini. Jadilah yang pertama membantu menjawab! ✨",
                font=("Segoe UI", 12),
                text_color=self.TEXT_MUTED
            ).pack(pady=28)
            return

        for idx, ans in enumerate(answers):
            ans_id = ans.get("answer_id", f"{pid}_ans_{idx}")
            ans_author = ans.get("author", "User")
            ans_time = ans.get("created_at", "")
            ans_raw = ans.get("content", "")

                                                                                 
            quote_block = None
            clean_text = ans_raw
            if ans_raw.startswith("[REPLY:") and "]\n" in ans_raw:
                header_part, clean_text = ans_raw.split("]\n", 1)
                header_part = header_part[len("[REPLY:"):]
                if "|" in header_part:
                    q_auth, q_txt = header_part.split("|", 1)
                    quote_block = {"author": q_auth, "text": q_txt}

            c_row = ctk.CTkFrame(self.thread_scroll, fg_color="transparent")
            c_row.pack(fill="x", padx=12, pady=7)

            c_av = ctk.CTkLabel(
                c_row,
                text=ans_author[0].upper() if ans_author else "U",
                width=40,
                height=40,
                corner_radius=20,
                fg_color="#EFE6FF",
                text_color=self.PURPLE_PRIMARY,
                font=("Segoe UI", 15, "bold")
            )
            c_av.pack(side="left", anchor="n", padx=(0, 12))

            c_body = ctk.CTkFrame(c_row, fg_color="transparent")
            c_body.pack(side="left", fill="x", expand=True)

            c_meta = ctk.CTkFrame(c_body, fg_color="transparent")
            c_meta.pack(anchor="w", pady=(0, 4))

            ctk.CTkLabel(
                c_meta,
                text=ans_author,
                font=("Segoe UI", 13, "bold"),
                text_color=self.TEXT_DARK
            ).pack(side="left")

            ctk.CTkLabel(
                c_meta,
                text=f"  •  {ans_time}",
                font=("Segoe UI", 11),
                text_color=self.TEXT_MUTED
            ).pack(side="left")

            c_bubble = ctk.CTkFrame(
                c_body,
                fg_color="#F4EEFF",
                corner_radius=16
            )
            c_bubble.pack(anchor="w", fill="x")

            if quote_block:
                qb = ctk.CTkFrame(c_bubble, fg_color="#E7DAFF", corner_radius=10)
                qb.pack(fill="x", padx=12, pady=(10, 4))

                ctk.CTkFrame(qb, width=3, fg_color=self.PURPLE_PRIMARY).pack(side="left", fill="y", padx=(8, 8), pady=5)
                qt_box = ctk.CTkFrame(qb, fg_color="transparent")
                qt_box.pack(side="left", fill="x", expand=True, pady=4)

                ctk.CTkLabel(
                    qt_box,
                    text=f"↩ {quote_block['author']}",
                    font=("Segoe UI", 10, "bold"),
                    text_color=self.PURPLE_DARK
                ).pack(anchor="w")

                ctk.CTkLabel(
                    qt_box,
                    text=quote_block["text"],
                    font=("Segoe UI", 11),
                    text_color=self.TEXT_MUTED,
                    wraplength=520,
                    justify="left"
                ).pack(anchor="w")

            ctk.CTkLabel(
                c_bubble,
                text=clean_text,
                font=("Segoe UI", 13),
                text_color=self.TEXT_DARK,
                wraplength=560,
                justify="left"
            ).pack(anchor="w", padx=14, pady=(10 if not quote_block else 6, 10))

                                                                      
            c_actions = ctk.CTkFrame(c_body, fg_color="transparent")
            c_actions.pack(anchor="w", pady=(4, 0))

            c_liked = ans_id in self.liked_items
            c_likes_num = ans.get("likes", 0) + (1 if c_liked else 0)
            ctk.CTkButton(
                c_actions,
                text=f"❤️ {c_likes_num}" if c_likes_num > 0 else "🤍 Suka",
                width=58,
                height=24,
                corner_radius=12,
                fg_color="#FCE8EE" if c_liked else "#F5F0FF",
                hover_color="#FAD6E1",
                text_color=self.PINK_DANGER if c_liked else self.TEXT_MUTED,
                font=("Segoe UI", 11, "bold"),
                command=lambda aid=ans_id: self._toggle_like(aid)
            ).pack(side="left", padx=(0, 8))

            ctk.CTkButton(
                c_actions,
                text="↩  Tinggalkan komentar",
                height=24,
                corner_radius=12,
                fg_color="transparent",
                hover_color="#EFE6FF",
                text_color=self.PURPLE_PRIMARY,
                font=("Segoe UI", 11, "bold"),
                command=lambda q={"author": ans_author, "text": clean_text}: self._focus_comment_input(q)
            ).pack(side="left")

    def _toggle_like(self, item_id):
        if item_id in self.liked_items:
            self.liked_items.remove(item_id)
        else:
            self.liked_items.add(item_id)
        self.show_community()

    def _change_comment_sort(self, order):
        self.community_sort_order = order
        self.show_community()

    def _focus_comment_input(self, quote_dict):
        self.community_reply_quote = quote_dict
        self.show_community()
        if hasattr(self, "comm_comment_entry") and self.comm_comment_entry.winfo_exists():
            self.comm_comment_entry.focus_set()

    def _cancel_reply_quote(self):
        self.community_reply_quote = None
        self.show_community()

    def _insert_comment_token(self, token):
        if hasattr(self, "comm_comment_entry") and self.comm_comment_entry.winfo_exists():
            self.comm_comment_entry.insert("end", token)
            self.comm_comment_entry.focus_set()

    def _submit_thread_comment(self):
        if not hasattr(self, "comm_comment_entry") or not self.comm_comment_entry.winfo_exists():
            return
        text = self.comm_comment_entry.get().strip()
        if not text:
            if not self.selected_post_id:
                self._open_new_post_modal()
            return

                                                                                                     
        if not self.selected_post_id:
            try:
                created = self._create_community_post(text[:60], "Belajar", text)
                self.selected_post_id = created.get("post_id")
                self.community_filter_tag = "Semua"
                self.show_community()
            except ValueError as err:
                messagebox.showerror("Postingan", str(err))
            return

        payload = text
        if self.community_reply_quote:
            q_author = self.community_reply_quote["author"]
            q_text = self.community_reply_quote["text"].replace("\n", " ")[:90]
            payload = f"[REPLY:{q_author}|{q_text}]\n{text}"

        try:
            self._add_community_reply(self.selected_post_id, payload)
        except ValueError as err:
            messagebox.showerror("Komentar", str(err))
            return

        self.community_reply_quote = None
        self.show_community()

                                                                               
                
                                                                               

    def show_focus(self):
        self._enter_fullscreen_focus()
        self.clear_content()

        user = self.accounts.current_user
        subjects = user.subjects if user.subjects else ["Object-Oriented Programming"]
        if not self.focus_subject or self.focus_subject not in subjects:
            self.focus_subject = subjects[0]

        root = ctk.CTkFrame(self.content, fg_color=self.BG_MAIN)
        root.pack(fill="both", expand=True, padx=26, pady=18)

        topbar = ctk.CTkFrame(root, fg_color="transparent")
        topbar.pack(fill="x", pady=(0, 10))

        ctk.CTkButton(
            topbar,
            text="←",
            width=40,
            height=40,
            corner_radius=20,
            fg_color=self.BG_CARD,
            hover_color=self.BG_PILL,
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 18, "bold"),
            command=self._handle_focus_back
        ).pack(side="left")

        ctk.CTkLabel(
            topbar,
            text="  📖  MagerLess",
            font=("Segoe UI", 21, "bold"),
            text_color=self.PURPLE_PRIMARY
        ).pack(side="left", padx=10)

        ctk.CTkButton(
            topbar,
            text="✕",
            width=40,
            height=40,
            corner_radius=20,
            fg_color=self.BG_CARD,
            hover_color="#FADCE4",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 15, "bold"),
            command=self._handle_focus_back
        ).pack(side="right")

        ctk.CTkLabel(
            topbar,
            text="  🔒  Focus Mode  ",
            height=36,
            corner_radius=18,
            fg_color="#E4D7FF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 12, "bold")
        ).pack(side="right", padx=12)


        workspace = ctk.CTkScrollableFrame(
            root,
            fg_color="transparent",
            corner_radius=0
        )
        workspace.pack(
            fill="both",
            expand=True,
            pady=(2, 12)
        )

        workspace.grid_columnconfigure(0, weight=6)
        workspace.grid_columnconfigure(1, weight=4)
        workspace.grid_rowconfigure(0, weight=1)

        left_stage = ctk.CTkFrame(workspace, fg_color="transparent")
        left_stage.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        pill_row = ctk.CTkFrame(left_stage, fg_color="transparent")
        pill_row.pack(pady=(2, 8))

        self.focus_subject_option = ctk.CTkOptionMenu(
            pill_row,
            values=subjects,
            width=260,
            height=38,
            corner_radius=19,
            fg_color="#E7DCFF",
            button_color="#DCD0FA",
            button_hover_color="#CEBEFA",
            text_color=self.TEXT_DARK,
            dropdown_fg_color=self.BG_CARD,
            dropdown_text_color=self.TEXT_DARK,
            font=("Segoe UI", 13, "bold"),
            command=lambda val: setattr(self, "focus_subject", val)
        )
        self.focus_subject_option.set(self.focus_subject)
        self.focus_subject_option.pack(side="left", padx=4)

        self.focus_duration_entry = ctk.CTkEntry(
            pill_row,
            width=74,
            height=38,
            corner_radius=19,
            fg_color=self.BG_CARD,
            border_color="#D8C8FA",
            text_color=self.TEXT_DARK,
            justify="center",
            font=("Segoe UI", 13, "bold")
        )
        self.focus_duration_entry.insert(0, str(self.focus_target_minutes))
        self.focus_duration_entry.pack(side="left", padx=4)
        self.focus_duration_entry.bind("<KeyRelease>", lambda e: self._sync_target_preview())

        ctk.CTkLabel(
            pill_row,
            text="min",
            font=("Segoe UI", 12, "bold"),
            text_color=self.TEXT_MUTED
        ).pack(side="left", padx=(2, 0))

        ctk.CTkLabel(
            left_stage,
            text="Let's focus and learn!",
            font=("Segoe UI", 21, "bold"),
            text_color=self.TEXT_DARK
        ).pack(pady=(2, 8))

        self.focus_ring_container = ctk.CTkFrame(left_stage, fg_color="transparent", width=236, height=236)
        self.focus_ring_container.pack(pady=2)
        self.focus_ring_container.pack_propagate(False)

        init_ring = self._render_ring_image(
            diameter=236,
            thickness=16,
            progress=0.72,
            bg_hex=self.BG_MAIN,
            track_hex=self.PURPLE_TRACK,
            fill_hex=self.PURPLE_PRIMARY,
            show_knob=True
        )
        self.focus_ring_label = ctk.CTkLabel(self.focus_ring_container, text="", image=init_ring)
        self.focus_ring_label.place(relx=0.5, rely=0.5, anchor="center")

        center_text_box = ctk.CTkFrame(self.focus_ring_container, fg_color="transparent")
        center_text_box.place(relx=0.5, rely=0.5, anchor="center")

        self.timer_label = ctk.CTkLabel(
            center_text_box,
            text="25:00",
            font=("Segoe UI", 42, "bold"),
            text_color=self.TEXT_DARK
        )
        self.timer_label.pack()

        self.timer_target_label = ctk.CTkLabel(
            center_text_box,
            text=f"/ {self.focus_target_minutes:02d}:00",
            font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_MUTED
        )
        self.timer_target_label.pack()

        cat_focus = self._cat_image((225, 145))
        if cat_focus:
            ctk.CTkLabel(left_stage, text="", image=cat_focus).pack(pady=(2, 2))

        self.focus_status = ctk.CTkLabel(
            left_stage,
            text="🐱  Siap fokus. Klik Start Session untuk memulai timer.",
            font=("Segoe UI", 12),
            text_color=self.TEXT_MUTED
        )
        self.focus_status.pack(pady=(0, 6))

        goal_card = ctk.CTkFrame(
            left_stage,
            fg_color="#F1E9FF",
            corner_radius=20,
            border_width=1,
            border_color="#E2D3FF"
        )
        goal_card.pack(fill="x", padx=12, pady=(2, 0))

        ctk.CTkLabel(
            goal_card,
            text="🎯",
            width=38,
            height=38,
            corner_radius=19,
            fg_color="#E2D3FF",
            font=("Segoe UI", 16)
        ).pack(side="left", padx=(14, 10), pady=12)

        goal_mid = ctk.CTkFrame(goal_card, fg_color="transparent")
        goal_mid.pack(side="left", fill="x", expand=True, pady=8)

        ctk.CTkLabel(
            goal_mid,
            text="Session Goal",
            font=("Segoe UI", 12, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w")

        self.session_goal_entry = ctk.CTkEntry(
            goal_mid,
            height=28,
            fg_color="transparent",
            border_width=0,
            text_color=self.TEXT_MUTED,
            font=("Segoe UI", 13)
        )
        self.session_goal_entry.insert(0, self.focus_goal_text)
        self.session_goal_entry.pack(fill="x")
        self.session_goal_entry.bind(
            "<KeyRelease>",
            lambda e: setattr(self, "focus_goal_text", self.session_goal_entry.get())
        )

        ctk.CTkButton(
            goal_card,
            text="✎",
            width=32,
            height=32,
            corner_radius=16,
            fg_color="transparent",
            hover_color="#E2D3FF",
            text_color=self.PURPLE_PRIMARY,
            font=("Segoe UI", 15),
            command=lambda: self.session_goal_entry.focus_set()
        ).pack(side="right", padx=12)

        right_panel = ctk.CTkFrame(workspace, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        qn_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.BG_CARD,
            corner_radius=22,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        qn_card.pack(fill="both", expand=True, pady=(0, 10))

        qn_head = ctk.CTkFrame(qn_card, fg_color="transparent")
        qn_head.pack(fill="x", padx=18, pady=(14, 8))

        ctk.CTkLabel(
            qn_head,
            text="📄  Quick Notes",
            font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

        self.focus_autosave_btn = ctk.CTkButton(
            qn_head,
            text="Auto-save  ✓",
            width=95,
            height=26,
            corner_radius=13,
            fg_color="#E8F8F0",
            hover_color="#D3F2E2",
            text_color=self.GREEN_ACCENT,
            font=("Segoe UI", 11, "bold"),
            command=self._save_focus_quick_note
        )
        self.focus_autosave_btn.pack(side="right")

        qn_inner = ctk.CTkFrame(
            qn_card,
            fg_color="#FAF7FF",
            corner_radius=16,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        qn_inner.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.focus_note_box = ctk.CTkTextbox(
            qn_inner,
            fg_color="transparent",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 13),
            wrap="word"
        )
        self.focus_note_box.pack(fill="both", expand=True, padx=10, pady=(8, 2))
        self.focus_note_box.bind("<KeyRelease>", self._on_focus_note_change)

        self.focus_note_counter = ctk.CTkLabel(
            qn_inner,
            text="0/500",
            font=("Segoe UI", 11),
            text_color=self.TEXT_MUTED
        )
        self.focus_note_counter.pack(anchor="e", padx=12, pady=(0, 6))

        snd_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.BG_CARD,
            corner_radius=22,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        snd_card.pack(fill="x", pady=(0, 10))

        snd_head = ctk.CTkFrame(snd_card, fg_color="transparent")
        snd_head.pack(fill="x", padx=18, pady=(14, 8))

        ctk.CTkLabel(
            snd_head,
            text="🎵  Ambient Sound",
            font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")

                                                                           
        track_keys = list(self.music_tracks) or list(MUSIC_TRACKS) or ["Belum ada file MP3"]
        display_to_key = {
            self._music_display_title(key): key
            for key in track_keys if key != "Belum ada file MP3"
        }
        display_tracks = list(display_to_key) or ["Belum ada file MP3"]
        selected_display = self._music_display_title(self.selected_track)
        self.ambient_option = ctk.CTkOptionMenu(
            snd_head,
            values=display_tracks,
            width=190,
            height=28,
            corner_radius=12,
            fg_color=self.BG_SOFT,
            button_color="#DFD0FF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 11, "bold"),
            command=self._change_ambient_track
        )
        if selected_display in display_tracks:
            self.ambient_option.set(selected_display)
        else:
            self.ambient_option.set(display_tracks[0])
            if display_tracks[0] != "Belum ada file MP3":
                self.selected_track = display_to_key[display_tracks[0]]
        self.ambient_option.pack(side="right")

        track_pill = ctk.CTkFrame(snd_card, fg_color="#F2EBFF", corner_radius=14)
        track_pill.pack(fill="x", padx=18, pady=(0, 10))

        ctk.CTkLabel(
            track_pill,
            text="🎧",
            width=30,
            height=30,
            corner_radius=15,
            fg_color="#FFFFFF",
            font=("Segoe UI", 13)
        ).pack(side="left", padx=(10, 8), pady=8)

        self.ambient_track_lbl = ctk.CTkLabel(
            track_pill,
            text=self.ambient_option.get(),
            font=("Segoe UI", 13, "bold"),
            text_color=self.PURPLE_PRIMARY
        )
        self.ambient_track_lbl.pack(side="left")

        ctk.CTkLabel(
            track_pill,
            text="▁▃▆▄▇▃▁",
            font=("Segoe UI", 13, "bold"),
            text_color=self.PURPLE_LIGHT
        ).pack(side="right", padx=12)

        vol_row = ctk.CTkFrame(snd_card, fg_color="transparent")
        vol_row.pack(fill="x", padx=18, pady=(0, 14))

        ctk.CTkLabel(vol_row, text="🔊", font=("Segoe UI", 14), text_color=self.TEXT_MUTED).pack(side="left", padx=(0, 8))

        vol_slider = ctk.CTkSlider(
            vol_row,
            from_=0,
            to=1,
            progress_color=self.PURPLE_PRIMARY,
            button_color="#FFFFFF",
            button_hover_color=self.BG_PILL,
            fg_color=self.PURPLE_TRACK,
            command=self._set_music_volume
        )
        vol_slider.set(self.ambient_volume)
        vol_slider.pack(side="left", fill="x", expand=True)

        music_controls = ctk.CTkFrame(snd_card, fg_color="transparent")
        music_controls.pack(fill="x", padx=18, pady=(0, 14))
        ctk.CTkButton(music_controls, text="▶ Play", width=90,
                      fg_color=self.PURPLE_PRIMARY, command=self.play_focus_music).pack(side="left", padx=(0, 8))
        ctk.CTkButton(music_controls, text="Ⅱ Pause", width=90,
                      fg_color="#A882E6", command=self.pause_focus_music).pack(side="left", padx=(0, 8))
        ctk.CTkButton(music_controls, text="■ Stop", width=90,
                      fg_color="#8B7A9F", command=self.stop_focus_music).pack(side="left")

        tip_card = ctk.CTkFrame(
            right_panel,
            fg_color=self.BG_CARD,
            corner_radius=22,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        tip_card.pack(fill="x")

        ctk.CTkLabel(
            tip_card,
            text="💡  Study Tip",
            font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=18, pady=(14, 6))

        ctk.CTkLabel(
            tip_card,
            text="Pelan-pelan, kamu sudah berada di jalur yang tepat! ✨",
            font=("Segoe UI", 13),
            text_color=self.TEXT_MUTED,
            wraplength=310,
            justify="center"
        ).pack(padx=18, pady=(0, 16))

        bottom_bar = ctk.CTkFrame(
            root,
            fg_color=self.BG_CARD,
            corner_radius=26,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        bottom_bar.pack(fill="x")
        bottom_bar.grid_columnconfigure((0, 1, 2), weight=1)

        pause_box = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        pause_box.grid(row=0, column=0, pady=10)

        self.focus_pause_button = ctk.CTkButton(
            pause_box,
            text="❚❚",
            width=46,
            height=46,
            corner_radius=23,
            fg_color=self.BG_PILL,
            hover_color="#DECFFF",
            text_color=self.TEXT_DARK,
            font=("Segoe UI", 14, "bold"),
            command=self.toggle_focus_pause
        )
        self.focus_pause_button.pack()

        self.focus_pause_label = ctk.CTkLabel(
            pause_box,
            text="Pause",
            font=("Segoe UI", 11, "bold"),
            text_color=self.TEXT_DARK
        )
        self.focus_pause_label.pack(pady=(2, 0))

        center_btn_box = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        center_btn_box.grid(row=0, column=1, pady=10)

        is_active = bool(self.focus_session and self.focus_session.status == "Active")
        self.focus_primary_button = ctk.CTkButton(
            center_btn_box,
            text="■   End Session" if is_active else "▶   Start Session",
            width=250,
            height=50,
            corner_radius=25,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF",
            font=("Segoe UI", 15, "bold"),
            command=self.finish_focus_session if is_active else self.start_focus_session
        )
        self.focus_primary_button.pack()

        prog_box = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        prog_box.grid(row=0, column=2, pady=10)

        ctk.CTkButton(
            prog_box,
            text="📊",
            width=46,
            height=46,
            corner_radius=23,
            fg_color="transparent",
            hover_color=self.BG_PILL,
            text_color=self.PURPLE_PRIMARY,
            font=("Segoe UI", 20),
            command=lambda: self._guarded_navigation(self.show_progress, "progress")
        ).pack()

        ctk.CTkLabel(
            prog_box,
            text="View Progress",
            font=("Segoe UI", 11, "bold"),
            text_color=self.TEXT_DARK
        ).pack(pady=(2, 0))

        self._sync_target_preview()
        self.update_timer()

    def _handle_focus_back(self):
        if self.focus_session and self.focus_session.status == "Active":
            messagebox.showwarning(
                "Focus Mode aktif",
                "Selesaikan atau tekan 'End Session' terlebih dahulu sebelum keluar dari Focus Mode."
            )
            return
        self._exit_fullscreen_focus()

    def _sync_target_preview(self):
        if not hasattr(self, "focus_duration_entry") or not self.focus_duration_entry.winfo_exists():
            return
        try:
            mins = int(self.focus_duration_entry.get().strip())
            if 1 <= mins <= 720:
                self.focus_target_minutes = mins
        except ValueError:
            pass
        if not self.focus_session and hasattr(self, "timer_label") and self.timer_label.winfo_exists():
            self.timer_label.configure(text=f"{self.focus_target_minutes:02d}:00")
            self.timer_target_label.configure(text=f"/ {self.focus_target_minutes:02d}:00")

    def _discover_music_tracks(self):
                                                                                     
        self.music_dir.mkdir(parents=True, exist_ok=True)
        return {path.stem: path for path in sorted(self.music_dir.glob("*.mp3"), key=lambda p: p.name.lower())}

    def _ensure_music_player(self):
        if pygame is None:
            self.music_status_text = "Pygame belum terpasang. Jalankan: python -m pip install pygame"
            return False
        try:
            if not self.music_initialized:
                pygame.mixer.init()
                self.music_initialized = True
                pygame.mixer.music.set_volume(float(self.ambient_volume))
            return True
        except Exception as exc:
            self.music_status_text = f"Audio tidak dapat dibuka: {exc}"
            return False

    def _set_music_volume(self, value):
        self.ambient_volume = float(value)
        if self.music_initialized and pygame is not None:
            pygame.mixer.music.set_volume(self.ambient_volume)

    def _music_display_title(self, track_key):
                                                                          
        titles = {
            "lofi": "☁️ Lofi Dreams",
            "rainy": "🌧️ Rainy Afternoon",
            "piano": "🎹 Peaceful Piano",
            "fire": "🔥 Fireplace Ambience",
        }
        return titles.get(track_key.lower(), track_key.replace("_", " ").title())

    def _change_ambient_track(self, display_title):
        if display_title == "Belum ada file MP3":
            return
                                                                           
        self.selected_track = next(
            (key for key in self.music_tracks
             if self._music_display_title(key) == display_title),
            display_title
        )
        if hasattr(self, "ambient_track_lbl") and self.ambient_track_lbl.winfo_exists():
            self.ambient_track_lbl.configure(text=display_title)
                                                           
        if self.music_is_playing:
            self.play_focus_music()

    def play_focus_music(self):
        self.music_tracks = self._discover_music_tracks()
        track_path = self.music_tracks.get(self.selected_track)
        if not track_path:
            messagebox.showinfo("Focus Music", f"Letakkan file MP3 di folder:\n{self.music_dir}", parent=self)
            return
        if not self._ensure_music_player():
            messagebox.showerror("Focus Music", self.music_status_text, parent=self)
            return
        try:
            pygame.mixer.music.load(str(track_path))
            pygame.mixer.music.play(-1)
            pygame.mixer.music.set_volume(float(self.ambient_volume))
            self.music_is_playing = True
            self.music_status_text = f"Sedang diputar: {self.selected_track}"
        except Exception as exc:
            messagebox.showerror("Focus Music", f"Gagal memutar lagu: {exc}", parent=self)

    def pause_focus_music(self):
        if self.music_initialized and pygame is not None:
            if self.music_is_playing:
                pygame.mixer.music.pause()
                self.music_is_playing = False
            else:
                pygame.mixer.music.unpause()
                self.music_is_playing = True

    def stop_focus_music(self):
        if self.music_initialized and pygame is not None:
            pygame.mixer.music.stop()
        self.music_is_playing = False

    def _on_focus_note_change(self, event=None):
        if not hasattr(self, "focus_note_box") or not self.focus_note_box.winfo_exists():
            return
        text = self.focus_note_box.get("1.0", "end-1c")
        if len(text) > 500:
            self.focus_note_box.delete("1.500", "end")
            text = self.focus_note_box.get("1.0", "end-1c")
        if hasattr(self, "focus_note_counter") and self.focus_note_counter.winfo_exists():
            self.focus_note_counter.configure(text=f"{len(text)}/500")

    def _save_focus_quick_note(self):
        if not hasattr(self, "focus_note_box") or not self.focus_note_box.winfo_exists():
            return
        content = self.focus_note_box.get("1.0", "end").strip()
        if not content:
            return
        notes = self.dm.load_notes()
        note = QuickNote(f"N{uuid.uuid4().hex[:10]}", self.accounts.current_user.user_id, "focus")
        note.create_note(content)
        notes.append(note.to_dict())
        self.dm.save_notes(notes)
        if hasattr(self, "focus_autosave_btn") and self.focus_autosave_btn.winfo_exists():
            self.focus_autosave_btn.configure(text="Saved  ✓")
            self.after(1500, lambda: self.focus_autosave_btn.configure(text="Auto-save  ✓")
                       if hasattr(self, "focus_autosave_btn") and self.focus_autosave_btn.winfo_exists() else None)

    def start_focus_session(self):
        if self.focus_session and self.focus_session.status == "Active":
            messagebox.showinfo("Focus Mode", "Sesi sedang berjalan.")
            return
        try:
            duration = int(self.focus_duration_entry.get().strip())
            if not 1 <= duration <= 720:
                raise ValueError
            self.focus_target_minutes = duration
        except ValueError:
            messagebox.showerror("Durasi tidak valid", "Masukkan durasi 1 sampai 720 menit.")
            return

        user = self.accounts.current_user
        session_id = f"S{int(time.time())}_{user.user_id}"
        music = FocusMusic()
        self.focus_validation = FocusValidation(checkpoint_minutes=15)
        subject = self.focus_subject_option.get() if hasattr(self, "focus_subject_option") else self.focus_subject
        self.focus_session = FocusSession(
            session_id, user.user_id, subject,
            duration, music, validation=self.focus_validation
        )
        self.focus_session.start_session()
        self.running = True
        self.start_time = time.monotonic()
        self.elapsed = 0

        if hasattr(self, "focus_primary_button") and self.focus_primary_button.winfo_exists():
            self.focus_primary_button.configure(
                text="■   End Session",
                command=self.finish_focus_session
            )
        if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
            self.focus_status.configure(text="✨  Focus session sedang berjalan...")
        self.update_timer()

    def toggle_focus_pause(self):
        if not self.focus_session or self.focus_session.status != "Active":
            return
        if self.running:
            self.focus_session.pause_session()
            self.focus_validation.pause_validation()
            self.running = False
            if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                self.focus_status.configure(text="⏸️  Sesi dijeda")
            if hasattr(self, "focus_pause_button") and self.focus_pause_button.winfo_exists():
                self.focus_pause_button.configure(text="▶")
                self.focus_pause_label.configure(text="Resume")
        else:
            self.focus_session.resume_session()
            self.focus_validation.resume_validation()
            self.running = True
            if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                self.focus_status.configure(text="✨  Focus session sedang berjalan...")
            if hasattr(self, "focus_pause_button") and self.focus_pause_button.winfo_exists():
                self.focus_pause_button.configure(text="❚❚")
                self.focus_pause_label.configure(text="Pause")
        self.update_timer()

    def finish_focus_session(self):
        if not self.focus_session or self.focus_session.status != "Active":
            return
        if self.running:
            self.focus_session.pause_session()
            self.focus_validation.pause_validation()
            self.running = False
        reflection = simpledialog.askstring(
            "Konfirmasi sesi",
            "Tuliskan hal yang sudah dipelajari (minimal 10 karakter):",
            parent=self
        )
        if not reflection or len(reflection.strip()) < 10:
            self.focus_session.resume_session()
            self.focus_validation.resume_validation()
            self.running = True
            if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                self.focus_status.configure(text="Sesi dilanjutkan. Refleksi minimal 10 karakter.")
            self.update_timer()
            return

        self._save_focus_quick_note()
        self.focus_validation.submit_checkpoint(reflection)
        self.focus_session.finish_early()
        self._save_focus_record()

        if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
            self.focus_status.configure(text="🎉  Sesi selesai dan tersimpan!")
        if hasattr(self, "focus_primary_button") and self.focus_primary_button.winfo_exists():
            self.focus_primary_button.configure(
                text="▶   Start Session",
                command=self.start_focus_session
            )
        if hasattr(self, "focus_pause_button") and self.focus_pause_button.winfo_exists():
            self.focus_pause_button.configure(text="❚❚")
            self.focus_pause_label.configure(text="Pause")

        self.focus_session = None
        self.focus_validation = None
        self.running = False
        self.focus_was_interrupted = False
        self.update_timer()

    def _save_focus_record(self):
        session = self.focus_session
        if not session:
            return

                                                                       
                                                                                
        elapsed_seconds = int(session.get_elapsed_time())
        actual_minutes = math.ceil(elapsed_seconds / 60) if elapsed_seconds > 0 else 0

        record = StudySessionRecord(
            session.session_id,
            session.user_id,
            session.subject,
            session.planned_minutes,
            actual_minutes,
            session.start_time,
            session.end_time,
            session.status
        )

        data = self.dm.load_sessions()
        data.append(record.to_dict())
        self.dm.save_sessions(data)

    def _stop_focus_without_saving(self):
        if self.focus_session and self.focus_session.status == "Active":
            self.focus_session.pause_session()
        self.focus_session = None
        self.focus_validation = None
        self.running = False
        self.elapsed = 0
        self.start_time = None

    def update_timer(self):
        if not hasattr(self, "timer_label") or not self.timer_label.winfo_exists():
            return

        if self.focus_session:
            total_target_sec = max(1, self.focus_session.planned_minutes * 60)
            elapsed_sec = int(self.focus_session.get_elapsed_time())
            remaining_sec = max(0, total_target_sec - elapsed_sec)
            mins, secs = divmod(remaining_sec, 60)
            self.timer_label.configure(text=f"{mins:02d}:{secs:02d}")
            if hasattr(self, "timer_target_label") and self.timer_target_label.winfo_exists():
                self.timer_target_label.configure(text=f"/ {self.focus_session.planned_minutes:02d}:00")

            ratio = remaining_sec / total_target_sec
            if hasattr(self, "focus_ring_label") and self.focus_ring_label.winfo_exists():
                ring = self._render_ring_image(
                    diameter=236,
                    thickness=16,
                    progress=ratio,
                    bg_hex=self.BG_MAIN,
                    track_hex=self.PURPLE_TRACK,
                    fill_hex=self.PURPLE_PRIMARY,
                    show_knob=True
                )
                self.focus_ring_label.configure(image=ring)
        else:
            self.timer_label.configure(text=f"{self.focus_target_minutes:02d}:00")
            if hasattr(self, "timer_target_label") and self.timer_target_label.winfo_exists():
                self.timer_target_label.configure(text=f"/ {self.focus_target_minutes:02d}:00")

        if self.focus_session and self.focus_session.status == "Active":
            if self.focus_session.is_time_up():
                self.focus_session.pause_session()
                self.running = False
                if self.focus_validation:
                    self.focus_validation.pause_validation()
                    reflection = simpledialog.askstring(
                        "Sesi selesai",
                        "Tuliskan ringkasan materi yang dipelajari (minimal 10 karakter):",
                        parent=self
                    )
                    if reflection:
                        self.focus_validation.submit_checkpoint(reflection)
                self._save_focus_quick_note()
                self.focus_session.auto_finish()
                self._save_focus_record()
                self.focus_session = None
                self.focus_validation = None
                self.running = False
                self.focus_was_interrupted = False
                self.focus_status.configure(text="🎉  Durasi selesai. Waktu tervalidasi berhasil disimpan.")
                if hasattr(self, "focus_primary_button") and self.focus_primary_button.winfo_exists():
                    self.focus_primary_button.configure(
                        text="▶   Start Session",
                        command=self.start_focus_session
                    )
            elif self.focus_validation and (
                self.focus_validation.has_pending_checkpoint()
                or self.focus_validation.check_checkpoint()
            ):
                                                                       
                                                                               
                self.focus_session.pause_session()
                self.focus_validation.pause_validation()
                self.running = False
                reflection = simpledialog.askstring(
                    "Checkpoint fokus",
                    "Apa yang sudah kamu pelajari? (minimal 10 karakter)",
                    parent=self
                )
                if self.focus_validation.submit_checkpoint(reflection or ""):
                                                                                   
                    self.focus_session.resume_session()
                    self.focus_validation.resume_validation()
                    self.running = True
                    self.focus_was_interrupted = False
                    if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                        self.focus_status.configure(text="✨  Checkpoint tersimpan. Focus session dilanjutkan...")
                else:
                    if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                        self.focus_status.configure(text="Dijeda. Isi refleksi minimal 10 karakter untuk lanjut.")
                    if hasattr(self, "focus_pause_button") and self.focus_pause_button.winfo_exists():
                        self.focus_pause_button.configure(text="▶")
                        self.focus_pause_label.configure(text="Resume")

        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
        self.timer_job = self.after(1000, self.update_timer)

    def _on_focus_lost(self, event=None):
        self.after(100, self._check_application_focus)

    def _check_application_focus(self):
        if self.focus_get() is not None:
            return

        if self.focus_session and self.focus_session.status == "Active" and self.running:
            self.focus_session.pause_session()
            self.focus_session.simulate_exit()

            if self.focus_validation:
                self.focus_validation.pause_validation()

            self.running = False
            self.focus_was_interrupted = True

            if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                self.focus_status.configure(
                    text="Aplikasi aktif lain terdeteksi. Timer dijeda."
                )

            if hasattr(self, "focus_pause_button") and self.focus_pause_button.winfo_exists():
                self.focus_pause_button.configure(text="▶")
                self.focus_pause_label.configure(text="Resume")

    def _on_focus_returned(self, event=None):
        if self.focus_was_interrupted and self.focus_session and self.focus_session.status == "Active":
            self.focus_was_interrupted = False
            if hasattr(self, "focus_status") and self.focus_status.winfo_exists():
                self.focus_status.configure(text="Aplikasi aktif kembali. Tekan Resume untuk melanjutkan sesi.")

                                                                               
                             
                                                                               

    def show_profile_page(self):
                                                                    
        self.clear_content()
        self._highlight_nav("settings")

        user = self.accounts.current_user
        if user is None:
            messagebox.showwarning("Login diperlukan", "Silakan login terlebih dahulu.", parent=self)
            return

        profile = user.get_profile()
        subjects_text = ", ".join(profile.get("subjects", []))
        education = profile.get("education_level") or "Belum diatur"

                            
        page = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        page.pack(fill="both", expand=True, padx=24, pady=18)

                                                
        header = ctk.CTkFrame(
            page, fg_color="#E9D9FF", corner_radius=24, height=132
        )
        header.pack(fill="x", pady=(0, 14))
        header.pack_propagate(False)

        header_icon = ctk.CTkLabel(
            header, text="⚙", width=66, height=66,
            corner_radius=20, fg_color=self.PURPLE_PRIMARY,
            text_color="#FFFFFF", font=("Segoe UI", 30, "bold")
        )
        header_icon.pack(side="left", padx=(24, 18), pady=24)

        header_text = ctk.CTkFrame(header, fg_color="transparent")
        header_text.pack(side="left", fill="both", expand=True, pady=23)

        ctk.CTkLabel(
            header_text, text="My Profile & Settings",
            font=("Segoe UI", 27, "bold"), text_color="#351568"
        ).pack(anchor="w")
        ctk.CTkLabel(
            header_text,
            text="Kelola informasi akun dan preferensi belajarmu di sini.",
            font=("Segoe UI", 13), text_color="#684A98"
        ).pack(anchor="w", pady=(3, 0))

                          
        summary = ctk.CTkFrame(
            page, fg_color=self.BG_CARD, corner_radius=22,
            border_width=1, border_color=self.BORDER_SOFT
        )
        summary.pack(fill="x", pady=(0, 14))
        summary.grid_columnconfigure((0, 1, 2), weight=1)

        summary_items = [
            ("👤", "Username", profile.get("username") or user.username),
            ("🎓", "Education Level", education),
            ("🐍", "Subjects", subjects_text or "Belum diatur"),
        ]

        for column, (symbol, label, value) in enumerate(summary_items):
            item = ctk.CTkFrame(summary, fg_color="#FAF7FF", corner_radius=16)
            item.grid(row=0, column=column, sticky="nsew", padx=9, pady=12)
            ctk.CTkLabel(
                item, text=symbol, font=("Segoe UI Emoji", 25),
                text_color=self.PURPLE_PRIMARY
            ).pack(anchor="w", padx=16, pady=(12, 2))
            ctk.CTkLabel(
                item, text=label, font=("Segoe UI", 11, "bold"),
                text_color=self.TEXT_MUTED
            ).pack(anchor="w", padx=16)
            ctk.CTkLabel(
                item, text=value, font=("Segoe UI", 15, "bold"),
                text_color=self.TEXT_DARK, wraplength=260,
                justify="left"
            ).pack(anchor="w", padx=16, pady=(3, 14))

                          
        edit_card = ctk.CTkFrame(
            page, fg_color=self.BG_CARD, corner_radius=22,
            border_width=1, border_color=self.BORDER_SOFT
        )
        edit_card.pack(fill="both", expand=True)

        ctk.CTkLabel(
            edit_card, text="✎  Edit Profile",
            font=("Segoe UI", 22, "bold"), text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24, pady=(20, 3))
        ctk.CTkLabel(
            edit_card,
            text="Perbarui preferensi belajar kamu dengan mudah.",
            font=("Segoe UI", 12), text_color=self.TEXT_MUTED
        ).pack(anchor="w", padx=26, pady=(0, 14))

        fields = ctk.CTkFrame(edit_card, fg_color="transparent")
        fields.pack(fill="x", padx=24)
        fields.grid_columnconfigure((0, 1), weight=1, uniform="profile_fields")

                                                                           
                                                                                
        username_box = ctk.CTkFrame(fields, fg_color="transparent")
        username_box.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=5)
        ctk.CTkLabel(
            username_box, text="Username",
            font=("Segoe UI", 12, "bold"), text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 5))
        username_entry = ctk.CTkEntry(
            username_box, height=44, corner_radius=13,
            fg_color="#F5F0FF", border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK
        )
        username_entry.pack(fill="x")
        username_entry.insert(0, profile.get("username") or user.username)
        username_entry.configure(state="disabled")

        education_box = ctk.CTkFrame(fields, fg_color="transparent")
        education_box.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        ctk.CTkLabel(
            education_box, text="Education Level",
            font=("Segoe UI", 12, "bold"), text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 5))

        self.edit_education = ctk.CTkOptionMenu(
            education_box,
            values=["SMP", "SMA / SMK", "Perguruan Tinggi", "Lainnya"],
            height=44, corner_radius=13,
            fg_color=self.PURPLE_PRIMARY,
            button_color=self.PURPLE_DARK,
            button_hover_color="#5736AE",
            text_color="#FFFFFF",
            font=("Segoe UI", 12)
        )
        self.edit_education.pack(fill="x")
        if profile.get("education_level"):
            self.edit_education.set(profile["education_level"])

        subjects_box = ctk.CTkFrame(fields, fg_color="transparent")
        subjects_box.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 5))
        ctk.CTkLabel(
            subjects_box, text="Subjects",
            font=("Segoe UI", 12, "bold"), text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 5))

        self.edit_subjects = ctk.CTkEntry(
            subjects_box, height=44, corner_radius=13,
            fg_color="#FAF7FF", border_color="#D7C4FA",
            text_color=self.TEXT_DARK,
            placeholder_text="Contoh: Python, Database, UI/UX"
        )
        self.edit_subjects.pack(fill="x")
        self.edit_subjects.insert(0, subjects_text)

        ctk.CTkLabel(
            subjects_box,
            text="Pisahkan setiap mata pelajaran menggunakan koma (,).",
            font=("Segoe UI", 11), text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(5, 0))

        self.profile_edit_message = ctk.CTkLabel(
            edit_card, text="", font=("Segoe UI", 11),
            text_color=self.PINK_DANGER
        )
        self.profile_edit_message.pack(anchor="w", padx=26, pady=(7, 0))

        buttons = ctk.CTkFrame(edit_card, fg_color="transparent")
        buttons.pack(anchor="w", padx=24, pady=(12, 20))

        ctk.CTkButton(
            buttons, text="💾  Simpan Perubahan",
            height=44, width=220, corner_radius=22,
            fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF", font=("Segoe UI", 13, "bold"),
            command=self.save_profile_edit
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            buttons, text="↺  Reset",
            height=44, width=120, corner_radius=22,
            fg_color="#FFFFFF", hover_color="#F1E9FF",
            border_width=1, border_color=self.PURPLE_LIGHT,
            text_color=self.PURPLE_DARK, font=("Segoe UI", 13, "bold"),
            command=self.reset_profile_edit
        ).pack(side="left")

    def show_profile_edit(self):
                                                                                 
        self.show_profile_page()

    def reset_profile_edit(self):
                                                                    
        user = self.accounts.current_user
        if user is None:
            return
        profile = user.get_profile()
        self.edit_education.set(profile.get("education_level") or "SMP")
        self.edit_subjects.delete(0, "end")
        self.edit_subjects.insert(0, ", ".join(profile.get("subjects", [])))
        if hasattr(self, "profile_edit_message") and self.profile_edit_message.winfo_exists():
            self.profile_edit_message.configure(text="Perubahan dikembalikan ke data tersimpan.",
                                                 text_color=self.TEXT_MUTED)

    def save_profile_edit(self):
        subjects = [
            item.strip() for item in self.edit_subjects.get().split(",")
            if item.strip()
        ]
        if not subjects:
            if hasattr(self, "profile_edit_message") and self.profile_edit_message.winfo_exists():
                self.profile_edit_message.configure(
                    text="Masukkan minimal satu mata pelajaran.",
                    text_color=self.PINK_DANGER
                )
            else:
                messagebox.showerror("Profil", "Masukkan minimal satu mata pelajaran.", parent=self)
            return

        try:
            self.accounts.update_profile(self.edit_education.get(), subjects)
            messagebox.showinfo("Berhasil", "Profil berhasil diperbarui.", parent=self)
            self.show_profile_page()
        except (ValueError, AttributeError) as error:
            if hasattr(self, "profile_edit_message") and self.profile_edit_message.winfo_exists():
                self.profile_edit_message.configure(text=str(error), text_color=self.PINK_DANGER)
            else:
                messagebox.showerror("Gagal menyimpan profil", str(error), parent=self)

    def logout_user(self):
        self._stop_focus_without_saving()
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.running = False
        self.start_time = None
        self.elapsed = 0
        self.focus_session = None
        self.accounts.logout()

        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.destroy()
        if hasattr(self, "content") and self.content.winfo_exists():
            self.content.destroy()

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.show_login()

    def show_music(self):
        self.clear_content()
        self.music_tracks = self._discover_music_tracks()
        card = ctk.CTkFrame(self.content, fg_color=self.BG_CARD, corner_radius=24,
                            border_width=1, border_color=self.BORDER_SOFT)
        card.pack(fill="both", expand=True, padx=32, pady=28)
        ctk.CTkLabel(card, text="🎵  Focus Music", font=("Segoe UI", 26, "bold"),
                     text_color=self.TEXT_DARK).pack(pady=(30, 14))
        ctk.CTkLabel(card, text=f"Folder musik: {self.music_dir}", wraplength=700,
                     text_color=self.TEXT_MUTED).pack(pady=6)
                                                                           
                                                              
        display_names = {
            key: self._music_display_title(key) for key in self.music_tracks
        }
        names = list(display_names.values()) or ["Belum ada file MP3"]
        chooser = ctk.CTkOptionMenu(card, values=names, width=300,
                                    command=self._change_ambient_track,
                                    fg_color=self.PURPLE_PRIMARY)
        if self.selected_track in display_names:
            chooser.set(display_names[self.selected_track])
        else:
            chooser.set(names[0])
            if self.music_tracks:
                self.selected_track = next(iter(self.music_tracks))
        chooser.pack(pady=12)
        ctk.CTkLabel(card, text=self.music_status_text, wraplength=650,
                     text_color=self.TEXT_DARK).pack(pady=8)
        controls = ctk.CTkFrame(card, fg_color="transparent")
        controls.pack(pady=12)
        ctk.CTkButton(controls, text="▶ Play", command=self.play_focus_music,
                      fg_color=self.PURPLE_PRIMARY).pack(side="left", padx=5)
        ctk.CTkButton(controls, text="Ⅱ Pause / Resume", command=self.pause_focus_music,
                      fg_color="#A882E6").pack(side="left", padx=5)
        ctk.CTkButton(controls, text="■ Stop", command=self.stop_focus_music,
                      fg_color="#8B7A9F").pack(side="left", padx=5)
        ctk.CTkLabel(card, text="Volume", text_color=self.TEXT_MUTED).pack(pady=(18, 4))
        volume = ctk.CTkSlider(card, from_=0, to=1, command=self._set_music_volume,
                               progress_color=self.PURPLE_PRIMARY)
        volume.set(self.ambient_volume)
        volume.pack(fill="x", padx=100, pady=8)
        ctk.CTkLabel(card, text=f"{len(self.music_tracks)} file MP3 ditemukan",
                     text_color=self.PURPLE_PRIMARY).pack(pady=8)

    def _get_user_stats(self):
        user = self.accounts.current_user
        records = [
            StudySessionRecord.from_dict(d)
            for d in self.dm.load_sessions()
            if d.get("user_id") == user.user_id
        ]
        stats = StudyStatistics(user.user_id, records)
        unlock = FeatureUnlock()
        unlock.refresh(stats)
        return stats, unlock

    def is_feature_unlocked(self, feature):
        stats, unlock = self._get_user_stats()
        return unlock.check_unlock(feature)

    def show_locked_feature(self, feature):
        stats, unlock = self._get_user_stats()
        missing = unlock.get_missing_minutes(feature)
        self.clear_content()
        ctk.CTkLabel(self.content, text=f"🔒  {feature} masih terkunci", font=("Segoe UI", 26, "bold"), text_color=self.TEXT_DARK).pack(pady=40)
        ctk.CTkLabel(self.content, text=f"Kumpulkan {missing} menit belajar lagi untuk membuka fitur ini.", wraplength=600, text_color=self.TEXT_MUTED).pack(pady=10)
        ctk.CTkButton(self.content, text="Mulai Focus Mode", fg_color=self.PURPLE_PRIMARY, corner_radius=20, command=self.show_focus).pack(pady=20)

    
    def show_progress(self):
                                                                  

        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid(row=0, column=0, sticky="nsew")

        self._highlight_nav("progress")
        self.clear_content()

                                                            
        stats, unlock = self._get_user_stats()

        total_minutes = stats.get_total_minutes()
        total_sessions = stats.get_total_sessions()

        hours = total_minutes // 60
        mins = total_minutes % 60

        records = stats.get_session_history()

        user_quiz_results = [
            r for r in self.dm.load_quiz_results()
            if r.get("user_id") == self.accounts.current_user.user_id
        ]

        quiz_scores = [r.get("percent", 0) for r in user_quiz_results]

        summary = ProgressManager(
            total_minutes, quiz_scores
        ).get_summary()

        level = summary["level"]
        progress = max(0, min(100, summary["progress"]))
        average = summary["average_score"]
        difficulty = summary["difficulty"].title()
        quiz_count = len(user_quiz_results)
        highest_score = max(quiz_scores) if quiz_scores else 0
        passed_quiz = sum(
            1 for score in quiz_scores if score >= 70
        )
        pass_percentage = (
            round((passed_quiz / quiz_count) * 100)
            if quiz_count > 0 else 0
        )

                                                   
        PURPLE = "#7544C8"
        PURPLE_SOFT = "#F0E8FF"
        BLUE_SOFT = "#E8F1FF"
        ORANGE_SOFT = "#FFF2E3"
        GREEN_SOFT = "#E5F7EF"

        WHITE = "#FFFFFF"
        TEXT = "#29164F"
        MUTED = "#82749D"
        BORDER = "#EAE2F5"

                                                        
        main = ctk.CTkScrollableFrame(
            self.content,
            fg_color=WHITE,
            corner_radius=28,
            border_width=1,
            border_color=BORDER,
            scrollbar_button_color="#C8B5E8",
            scrollbar_button_hover_color=PURPLE
        )
        main.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=20
        )

                                                    
        header = ctk.CTkFrame(
            main,
            fg_color="transparent"
        )
        header.pack(
            fill="x",
            padx=28,
            pady=(22, 15)
        )

        header_left = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )
        header_left.pack(side="left")

        ctk.CTkLabel(
            header_left,
            text="▥",
            width=54,
            height=54,
            corner_radius=15,
            fg_color=PURPLE,
            text_color=WHITE,
            font=("Segoe UI", 30, "bold")
        ).pack(side="left", padx=(0, 15))

        title_box = ctk.CTkFrame(
            header_left,
            fg_color="transparent"
        )
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box,
            text="Study Progress",
            font=("Segoe UI", 27, "bold"),
            text_color=TEXT
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box,
            text="Pantau progres belajarmu di sini!",
            font=("Segoe UI", 14),
            text_color=MUTED
        ).pack(anchor="w")

        
                             
        filter_frame = ctk.CTkFrame(
            header,
            width=155,
            height=42,
            corner_radius=22,
            fg_color="#F8F5FF",
            border_width=1,
            border_color=BORDER
        )
        filter_frame.pack(side="right", pady=5)
        filter_frame.pack_propagate(False)

        ctk.CTkLabel(
            filter_frame,
            text="▦  Semua Waktu   ⌄",
            fg_color="transparent",
            text_color=TEXT,
            font=("Segoe UI", 12, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")


        ctk.CTkFrame(
            main,
            height=2,
            fg_color="#EEE8F7"
        ).pack(fill="x", padx=28, pady=(0, 17))

                                                              
        stats_row = ctk.CTkFrame(
            main,
            fg_color="transparent"
        )
        stats_row.pack(
            fill="x",
            padx=35,
            pady=(0, 20)
        )

        stats_row.grid_columnconfigure(
            (0, 1, 2, 3),
            weight=1,
            uniform="stats"
        )

        stats_row.grid_rowconfigure((0, 1), weight=0)

        def create_stat_card(
            column, icon, title, value,
            color, icon_color, subtitle=None, row=0
        ):
            card = ctk.CTkFrame(
                stats_row,
                fg_color=color,
                corner_radius=20,
                border_width=1,
                border_color=BORDER,
                height=125
            )
            card.grid(
                row=row,
                column=column,
                sticky="nsew",
                padx=9,
                pady=10
            )
            card.grid_propagate(False)

            icon_box = ctk.CTkFrame(
                card,
                width=55,
                height=55,
                corner_radius=28,
                fg_color=WHITE
            )
            icon_box.pack(
                side="left",
                padx=(13, 10),
                pady=20
            )
            icon_box.pack_propagate(False)

            ctk.CTkLabel(
                icon_box,
                text=icon,
                font=("Segoe UI Emoji", 25),
                text_color=icon_color
            ).place(relx=0.5, rely=0.5, anchor="center")

            info = ctk.CTkFrame(
                card,
                fg_color="transparent"
            )
            info.pack(
                side="left",
                fill="both",
                expand=True,
                pady=19
            )

            ctk.CTkLabel(
                info,
                text=title,
                font=("Segoe UI", 12, "bold"),
                text_color=TEXT,
                wraplength=145,
                justify="left"
            ).pack(anchor="w")

            ctk.CTkLabel(
                info,
                text=value,
                font=("Segoe UI", 20, "bold"),
                text_color=TEXT
            ).pack(anchor="w", pady=(3, 0))

            if subtitle:
                ctk.CTkLabel(
                    info,
                    text=subtitle,
                    font=("Segoe UI", 10),
                    text_color=MUTED,
                    wraplength=140,
                    justify="left"
                ).pack(anchor="w", pady=(2, 0))

            return card

        create_stat_card(
            0, "⏱", "Total Waktu Belajar",
            f"{hours}j {mins}m",
            PURPLE_SOFT, PURPLE
        )

        create_stat_card(
            1, "▤", "Total Sesi",
            str(total_sessions),
            BLUE_SOFT, "#3687D9"
        )

        create_stat_card(
            2, "🏆", "Level",
            level,
            ORANGE_SOFT, "#EAA329"
        )
        create_stat_card(
            0, "🧠", "Rata-rata Nilai Quiz",
            f"{average}%",
            PURPLE_SOFT, PURPLE,
            "Rata-rata hasil kuis", row=1
        )

        create_stat_card(
            1, "📝", "Total Quiz",
            str(quiz_count),
            BLUE_SOFT, "#3687D9",
            "Kuis yang telah dikerjakan", row=1
        )

        create_stat_card(
            2, "🏅", "Nilai Tertinggi",
            f"{highest_score}%",
            ORANGE_SOFT, "#EAA329",
            "Pencapaian terbaik", row=1
        )

        create_stat_card(
            3, "📈", "Tingkat Keberhasilan",
            f"{pass_percentage}%",
            GREEN_SOFT, "#24A879",
            "Kuis nilai minimal 70", row=1
        )
                              
        progress_card = ctk.CTkFrame(
            stats_row,
            fg_color=GREEN_SOFT,
            corner_radius=20,
            border_width=1,
            border_color=BORDER,
            height=125
        )
        progress_card.grid(
            row=0,
            column=3,
            sticky="nsew",
            padx=9,
            pady=10
        )
        progress_card.grid_propagate(False)

        ctk.CTkLabel(
            progress_card,
            text="🎯",
            font=("Segoe UI Emoji", 30)
        ).pack(anchor="w", padx=15, pady=(12, 0))

        ctk.CTkLabel(
            progress_card,
            text="Progress Level Berikutnya",
            font=("Segoe UI", 11, "bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=15)

        ctk.CTkLabel(
            progress_card,
            text=f"{progress}%",
            font=("Segoe UI", 22, "bold"),
            text_color=TEXT
        ).pack(anchor="w", padx=15)

        level_bar = ctk.CTkProgressBar(
            progress_card,
            height=9,
            corner_radius=10,
            fg_color="#CDEBDD",
            progress_color="#24A879"
        )
        level_bar.pack(
            fill="x",
            padx=15,
            pady=(3, 10)
        )
        level_bar.set(progress / 100)

                                                       
        summary_card = ctk.CTkFrame(
            main,
            fg_color=WHITE,
            corner_radius=23,
            border_width=1,
            border_color=BORDER
        )
        summary_card.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=(0, 25)
        )

                          
        ctk.CTkLabel(
            summary_card,
            text="▥   Ringkasan",
            font=("Segoe UI", 18, "bold"),
            text_color=TEXT
        ).pack(
            anchor="w",
            padx=22,
            pady=(17, 12)
        )

        ctk.CTkFrame(
            summary_card,
            height=2,
            fg_color="#EEE8F7"
        ).pack(fill="x", padx=22)

                        
        summary_body = ctk.CTkFrame(
            summary_card,
            fg_color="transparent"
        )
        summary_body.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=15
        )

        summary_body.grid_columnconfigure(0, weight=1)
        summary_body.grid_columnconfigure(1, weight=1)
        summary_body.grid_columnconfigure(2, weight=0, minsize=210)
        summary_body.grid_rowconfigure(0, weight=1)

                                                        
        feature_box = ctk.CTkFrame(
            summary_body,
            fg_color="transparent"
        )
        feature_box.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 12)
        )

        ctk.CTkLabel(
            feature_box,
            text="☑  Status Fitur:",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT
        ).pack(anchor="w", pady=(0, 10))

        for feature in UNLOCK_THRESHOLDS:
            is_unlocked = unlock.check_unlock(feature)

            if is_unlocked:
                state = "Terbuka"
                color = "#24A879"
            else:
                missing = unlock.get_missing_minutes(feature)
                state = f"Terkunci, kurang {missing} menit"
                color = "#A080C9"

            ctk.CTkLabel(
                feature_box,
                text=f"✓  {feature}: {state}",
                font=("Segoe UI", 12),
                text_color=color,
                wraplength=270,
                justify="left"
            ).pack(anchor="w", pady=4)

                                                       
        account_box = ctk.CTkFrame(
            summary_body,
            fg_color="transparent"
        )
        account_box.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(15, 8)
        )

        ctk.CTkLabel(
            account_box,
            text="♟  Status Akun:",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT
        ).pack(anchor="w", pady=(0, 10))

        account_items = [
            f"✓  Rekomendasi kesulitan: {difficulty}"
        ]

        for item in account_items:
            ctk.CTkLabel(
                account_box,
                text=item,
                font=("Segoe UI", 12),
                text_color=TEXT,
                wraplength=270,
                justify="left"
            ).pack(anchor="w", pady=5)

                                                              
        mascot_box = ctk.CTkFrame(
            summary_body,
            fg_color="#F7F2FF",
            corner_radius=20,
            width=210
        )
        mascot_box.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=(5, 0)
        )
        mascot_box.grid_propagate(False)

                                           
        mascot_pil = self._load_mascot_pil("progress_mascot.png")

        if mascot_pil:
            mascot_pil.thumbnail(
                (190, 245),
                Image.Resampling.LANCZOS
            )

            mascot_img = ctk.CTkImage(
                light_image=mascot_pil,
                dark_image=mascot_pil,
                size=mascot_pil.size
            )

            self._image_refs.append(mascot_img)

            ctk.CTkLabel(
                mascot_box,
                text="",
                image=mascot_img
            ).pack(
                expand=True,
                pady=8
            )
        else:
            ctk.CTkLabel(
                mascot_box,
                text="❓",
                font=("Segoe UI Emoji", 75)
            ).pack(expand=True)

                                                          
        history_card = ctk.CTkFrame(
            summary_card,
            fg_color="#FAF8FF",
            corner_radius=17
        )
        history_card.pack(
            fill="x",
            padx=20,
            pady=(0, 18)
        )

        history_header = ctk.CTkFrame(
            history_card,
            fg_color="transparent"
        )
        history_header.pack(
            fill="x",
            padx=15,
            pady=(12, 5)
        )

        ctk.CTkLabel(
            history_header,
            text="🏆  Riwayat Sesi",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT
        ).pack(side="left")

        ctk.CTkLabel(
            history_header,
            text=f"{min(len(records), 10)} sesi terakhir",
            font=("Segoe UI", 10),
            text_color=MUTED
        ).pack(side="right")

        history_list = ctk.CTkScrollableFrame(
            history_card,
            height=200,
            fg_color="transparent",
            scrollbar_button_color="#C8B5E8",
            scrollbar_button_hover_color=PURPLE
        )
        history_list.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        if records:
            for record in reversed(records):
                ctk.CTkLabel(
                    history_list,
                    text=f"•  {record.get_record_summary()}",
                    font=("Segoe UI", 11),
                    text_color=TEXT,
                    anchor="w",
                    justify="left",
                    wraplength=850
                ).pack(
                    fill="x",
                    padx=8,
                    pady=5
                )
        else:
            ctk.CTkLabel(
                history_list,
                text="Belum ada sesi belajar yang tercatat.",
                font=("Segoe UI", 12),
                text_color=MUTED
            ).pack(
                anchor="w",
                padx=8,
                pady=10
            )

    def show_checklist(self):
        self.clear_content()
        user_id = self.accounts.current_user.user_id
        data_dir = Path(__file__).resolve().parents[2] / "magerless_data"
        data_dir.mkdir(parents=True, exist_ok=True)
        checklist_file = data_dir / "study_checklist.json"
        try:
            all_items = json.loads(checklist_file.read_text(encoding="utf-8")) if checklist_file.exists() else {}
        except (OSError, json.JSONDecodeError):
            all_items = {}
        tasks = all_items.get(user_id, [
            {"text": "Tentukan target belajar hari ini", "done": False},
            {"text": "Pelajari satu subtopik", "done": False},
            {"text": "Buat catatan ringkas", "done": False},
            {"text": "Kerjakan latihan atau quiz", "done": False},
            {"text": "Tulis refleksi belajar", "done": False},
        ])
        ctk.CTkLabel(self.content, text="Study Quest Checklist 🐾", font=("Segoe UI", 26, "bold"),
                     text_color=self.TEXT_DARK).pack(anchor="w", padx=30, pady=(24, 3))
        ctk.CTkLabel(self.content, text="Centang misi kecilmu. Setiap langkah membawamu lebih dekat ke tujuan!",
                     text_color=self.TEXT_MUTED).pack(anchor="w", padx=32, pady=(0, 14))
        board = ctk.CTkFrame(self.content, fg_color="#EAE0FF", corner_radius=22)
        board.pack(fill="both", expand=True, padx=30, pady=(0, 24))
        ctk.CTkFrame(board, fg_color="#D9C5F7", corner_radius=20).place(relx=.025, rely=.045, relwidth=.95, relheight=.91)
        face = ctk.CTkFrame(board, fg_color="#FFFFFF", corner_radius=20, border_width=1, border_color=self.BORDER_SOFT)
        face.place(relx=.025, rely=.02, relwidth=.95, relheight=.91)
        ctk.CTkLabel(face, text="🌷  Today's little missions", font=("Segoe UI", 18, "bold"),
                     text_color=self.TEXT_DARK).pack(anchor="w", padx=22, pady=(18, 8))
        progress = ctk.CTkProgressBar(face, height=12, progress_color=self.PURPLE_PRIMARY, fg_color=self.PURPLE_TRACK)
        progress.pack(fill="x", padx=22, pady=(0, 10))
        status = ctk.CTkLabel(face, text="", text_color=self.TEXT_MUTED)
        status.pack(anchor="w", padx=22, pady=(0, 8))
        rows = ctk.CTkFrame(face, fg_color="transparent")
        rows.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        vars_ = []

        def persist():
            all_items[user_id] = [{"text": t.get("text", "Misi belajar"), "done": v.get()} for t, v in zip(tasks, vars_)]
            checklist_file.write_text(json.dumps(all_items, ensure_ascii=False, indent=2), encoding="utf-8")
            done = sum(v.get() for v in vars_)
            progress.set(done / max(1, len(vars_)))
            status.configure(text=f"{done} dari {len(vars_)} misi selesai  ✨")

        for task in tasks:
            row = ctk.CTkFrame(rows, fg_color="#F7F2FF", corner_radius=14)
            row.pack(fill="x", pady=5)
            var = ctk.BooleanVar(value=bool(task.get("done")))
            vars_.append(var)
            ctk.CTkCheckBox(
                row,
                text=task.get("text", "Misi belajar"),
                variable=var,
                command=persist,
                font=("Segoe UI", 14),
                text_color=self.TEXT_DARK,
                fg_color=self.PURPLE_PRIMARY,
                hover_color=self.PURPLE_DARK,
                corner_radius=8
            ).pack(anchor="w", padx=14, pady=12)
        persist()
        ctk.CTkButton(
            face,
            text="↻  Reset checklist",
            command=lambda: ([(v.set(False)) for v in vars_], persist()),
            fg_color=self.BG_PILL,
            text_color=self.TEXT_DARK,
            hover_color="#DCCBFA",
            corner_radius=18
        ).pack(anchor="e", padx=22, pady=(0, 16))

                                                                           
                                                                      
                                                                           

    FLASHCARD_TIPS = [
        "Ulangi kartu yang sulit minimal 2 kali untuk hasil lebih baik!",
        "Coba jawab dalam hati dulu sebelum melihat jawaban.",
        "Belajar 15 menit setiap hari lebih efektif daripada sekali lama.",
        "Jelaskan jawabanmu dengan kata-katamu sendiri.",
    ]

    def show_flashcard(self):
        self.clear_content()

        user_id = self.accounts.current_user.user_id
        self.flashcard_all = [
            d for d in self.dm.load_flashcards() if d.get("user_id") == user_id
        ]
        self.flashcard_items = []
        self.flashcard_index = 0
        self.flashcard_answer_visible = False

        subjects = sorted({d.get("subject", "Umum") for d in self.flashcard_all})
        subject_values = ["Semua Mata Pelajaran"] + subjects

        main = ctk.CTkFrame(self.content, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=28, pady=22)

                                                  
        header = ctk.CTkFrame(main, fg_color="transparent")
        header.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(
            header, text="🗂", width=58, height=48, corner_radius=14,
            fg_color=self.PURPLE_PRIMARY, text_color="#FFFFFF",
            font=("Segoe UI", 22)
        ).pack(side="left", anchor="n", padx=(0, 14))

        head_text = ctk.CTkFrame(header, fg_color="transparent")
        head_text.pack(side="left")
        ctk.CTkLabel(
            head_text, text="Flashcards", font=("Segoe UI", 30, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(anchor="w")
        ctk.CTkLabel(
            head_text, text="Belajar lebih mudah dengan kartu pintar ✨",
            font=("Segoe UI", 13), text_color=self.TEXT_MUTED
        ).pack(anchor="w")

        ctk.CTkButton(
            header, text="+   Buat Flashcard", width=180, height=46,
            corner_radius=23, fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
            font=("Segoe UI", 14, "bold"), command=self.create_flashcard
        ).pack(side="right")

                                                               
        body = ctk.CTkFrame(main, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0)
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)

                                
        filter_bar = ctk.CTkFrame(
            left, fg_color=self.BG_CARD, corner_radius=24,
            border_width=1, border_color=self.BORDER_SOFT
        )
        filter_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        menu_style = dict(
            height=38, corner_radius=16, fg_color=self.BG_CARD,
            button_color=self.BG_CARD, button_hover_color=self.BG_SOFT,
            text_color=self.TEXT_DARK, dropdown_fg_color=self.BG_CARD,
            dropdown_text_color=self.TEXT_DARK, dropdown_hover_color=self.BG_SOFT,
            font=("Segoe UI", 12, "bold"), anchor="w",
            command=self._on_flashcard_filter
        )

        self.fc_subject_menu = ctk.CTkOptionMenu(
            filter_bar, values=subject_values, width=215, **menu_style
        )
        self.fc_subject_menu.set("Semua Mata Pelajaran")
        self.fc_subject_menu.pack(side="left", padx=(10, 0), pady=7)

        ctk.CTkFrame(filter_bar, width=1, height=24, fg_color=self.BORDER_SOFT).pack(side="left", padx=4)

        self.fc_status_menu = ctk.CTkOptionMenu(
            filter_bar, values=["Semua", "Dikuasai", "Belum Dikuasai"],
            width=150, **menu_style
        )
        self.fc_status_menu.set("Semua")
        self.fc_status_menu.pack(side="left", pady=7)

        ctk.CTkFrame(filter_bar, width=1, height=24, fg_color=self.BORDER_SOFT).pack(side="left", padx=4)

        self.fc_sort_menu = ctk.CTkOptionMenu(
            filter_bar, values=["Urutkan: Terbaru", "Urutkan: Terlama"],
            width=175, **menu_style
        )
        self.fc_sort_menu.set("Urutkan: Terbaru")
        self.fc_sort_menu.pack(side="left", padx=(0, 10), pady=7)

                                   
        card = ctk.CTkFrame(
            left, fg_color=self.BG_CARD, corner_radius=30,
            border_width=2, border_color=self.PURPLE_LIGHT
        )
        card.grid(row=1, column=0, sticky="nsew")

        card_top = ctk.CTkFrame(card, fg_color="transparent")
        card_top.pack(fill="x", padx=22, pady=(20, 0))

        self.fc_subject_badge = ctk.CTkLabel(
            card_top, text="", height=38, corner_radius=19,
            fg_color=self.BG_PILL, text_color=self.PURPLE_DARK,
            font=("Segoe UI", 13, "bold")
        )
        self.fc_subject_badge.pack(side="left")

        self.fc_counter_badge = ctk.CTkLabel(
            card_top, text="0 / 0", width=90, height=38, corner_radius=19,
            fg_color=self.BG_PILL, text_color=self.TEXT_DARK,
            font=("Segoe UI", 14, "bold")
        )
        self.fc_counter_badge.pack(side="right")

        center = ctk.CTkFrame(card, fg_color="transparent")
        center.pack(expand=True, fill="x", padx=30)

        ctk.CTkLabel(center, text="💡", font=("Segoe UI", 46)).pack(pady=(6, 4))

        self.fc_question = ctk.CTkLabel(
            center, text="", font=("Segoe UI", 28, "bold"),
            text_color=self.PURPLE_DARK, wraplength=520, justify="center"
        )
        self.fc_question.pack(pady=(4, 8))

        self.fc_answer = ctk.CTkLabel(
            center, text="", font=("Segoe UI", 18, "bold"),
            text_color=self.PURPLE_PRIMARY, wraplength=520, justify="center"
        )
        self.fc_answer.pack(pady=(0, 14))

                                                               
        self.fc_answer_bar = ctk.CTkFrame(left, fg_color="transparent")
        self.fc_answer_bar.grid(row=2, column=0, sticky="ew", pady=(12, 12))
        self.fc_answer_bar.grid_columnconfigure((0, 1), weight=1)

                                    
        nav = ctk.CTkFrame(left, fg_color="transparent")
        nav.grid(row=3, column=0, sticky="ew")
        nav.grid_columnconfigure(0, weight=2)
        nav.grid_columnconfigure(1, weight=3)
        nav.grid_columnconfigure(2, weight=2)

        self.fc_prev_btn = ctk.CTkButton(
            nav, text="←   Sebelumnya", height=52, corner_radius=26,
            fg_color=self.BG_CARD, hover_color=self.BG_SOFT,
            border_width=1, border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK, font=("Segoe UI", 14, "bold"),
            command=self.prev_flashcard
        )
        self.fc_prev_btn.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.fc_shuffle_btn = ctk.CTkButton(
            nav, text="🔀   Acak Kartu", height=52, corner_radius=26,
            fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF", font=("Segoe UI", 14, "bold"),
            command=self.shuffle_flashcards
        )
        self.fc_shuffle_btn.grid(row=0, column=1, sticky="ew", padx=5)

        self.fc_next_btn = ctk.CTkButton(
            nav, text="Selanjutnya   →", height=52, corner_radius=26,
            fg_color=self.BG_CARD, hover_color=self.BG_SOFT,
            border_width=1, border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK, font=("Segoe UI", 14, "bold"),
            command=self.next_flashcard
        )
        self.fc_next_btn.grid(row=0, column=2, sticky="ew", padx=(10, 0))

                                                       
        right = ctk.CTkFrame(body, fg_color="transparent", width=290)
        right.grid(row=0, column=1, sticky="ns")
        right.pack_propagate(False)

        card_style = dict(
            fg_color=self.BG_CARD, corner_radius=24,
            border_width=1, border_color=self.BORDER_SOFT
        )

                          
        prog = ctk.CTkFrame(right, **card_style)
        prog.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            prog, text="📊  Progress Belajar", font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=20, pady=(16, 6))

        prog_body = ctk.CTkFrame(prog, fg_color="transparent")
        prog_body.pack(fill="x", padx=16, pady=(0, 16))

        ring_box = ctk.CTkFrame(prog_body, fg_color="transparent")
        ring_box.pack(side="left")
        self.fc_ring_label = ctk.CTkLabel(ring_box, text="")
        self.fc_ring_label.pack()
        self.fc_ring_pct = ctk.CTkLabel(
            ring_box, text="0%", font=("Segoe UI", 17, "bold"),
            text_color=self.TEXT_DARK, fg_color=self.BG_CARD
        )
        self.fc_ring_pct.place(relx=0.5, rely=0.5, anchor="center")

        prog_text = ctk.CTkFrame(prog_body, fg_color="transparent")
        prog_text.pack(side="left", padx=(12, 0))
        self.fc_studied_lbl = ctk.CTkLabel(
            prog_text, text="0 / 0", font=("Segoe UI", 22, "bold"),
            text_color=self.TEXT_DARK
        )
        self.fc_studied_lbl.pack(anchor="w")
        ctk.CTkLabel(
            prog_text, text="Kartu\nDipelajari", font=("Segoe UI", 12),
            text_color=self.TEXT_MUTED, justify="left"
        ).pack(anchor="w")

                   
        stat = ctk.CTkFrame(right, **card_style)
        stat.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            stat, text="⭐  Statistik", font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=20, pady=(16, 6))
        ctk.CTkFrame(stat, height=1, fg_color=self.BORDER_SOFT).pack(fill="x", padx=20, pady=(0, 4))

        def stat_row(icon, icon_bg, label, color):
            row = ctk.CTkFrame(stat, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(
                row, text=icon, width=30, height=30, corner_radius=15,
                fg_color=icon_bg, text_color="#FFFFFF" if icon_bg != "transparent" else self.TEXT_DARK,
                font=("Segoe UI", 13, "bold")
            ).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(
                row, text=label, font=("Segoe UI", 13), text_color=self.TEXT_DARK
            ).pack(side="left")
            value = ctk.CTkLabel(
                row, text="0", font=("Segoe UI", 14, "bold"), text_color=color
            )
            value.pack(side="right")
            return value

        self.fc_benar_lbl = stat_row("✓", self.GREEN_ACCENT, "Benar", self.GREEN_ACCENT)
        self.fc_salah_lbl = stat_row("✕", self.PINK_DANGER, "Salah", self.PINK_DANGER)
        self.fc_mastered_lbl = stat_row("🏆", "transparent", "Mastered", self.PURPLE_PRIMARY)
        ctk.CTkFrame(stat, height=8, fg_color="transparent").pack()

                       
        tip = ctk.CTkFrame(right, **card_style)
        tip.pack(fill="both", expand=True)
        ctk.CTkLabel(
            tip, text="🏅  Tips Hari Ini", font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=20, pady=(16, 8))

        tip_body = ctk.CTkFrame(tip, fg_color="transparent")
        tip_body.pack(fill="x", padx=16, pady=(0, 16))
        ctk.CTkLabel(tip_body, text="💡", font=("Segoe UI", 28)).pack(side="left", padx=(0, 10))
        tip_text = self.FLASHCARD_TIPS[time.localtime().tm_yday % len(self.FLASHCARD_TIPS)]
        ctk.CTkLabel(
            tip_body, text=f"“{tip_text}”", font=("Segoe UI", 13),
            text_color=self.TEXT_DARK, wraplength=185, justify="left"
        ).pack(side="left", fill="x", expand=True)

        self._apply_flashcard_filters()

                                                                        
                                     
                                                                        

    def _on_flashcard_filter(self, _value=None):
        self._apply_flashcard_filters()

    def _apply_flashcard_filters(self):
        cards = list(self.flashcard_all)

        subject = self.fc_subject_menu.get()
        if subject != "Semua Mata Pelajaran":
            cards = [c for c in cards if c.get("subject", "Umum") == subject]

        status = self.fc_status_menu.get()
        if status == "Dikuasai":
            cards = [c for c in cards if c.get("mastered", False)]
        elif status == "Belum Dikuasai":
            cards = [c for c in cards if not c.get("mastered", False)]

        if self.fc_sort_menu.get() == "Urutkan: Terbaru":
            cards.reverse()                                        

        self.flashcard_items = cards
        self.flashcard_index = 0
        self.render_flashcard(show_answer=False)

    def _flashcard_save_fields(self, card, **fields):
                                                                   
        card.update(fields)
        all_cards = self.dm.load_flashcards()
        user_id = self.accounts.current_user.user_id
        for item in all_cards:
            if item.get("card_id") == card.get("card_id") and item.get("user_id") == user_id:
                item.update(fields)
        self.dm.save_flashcards(all_cards)

    def _update_flashcard_stats(self):
        cards = self.flashcard_all
        total = len(cards)
        mastered = sum(1 for c in cards if c.get("mastered", False))
        studied = sum(
            1 for c in cards
            if c.get("mastered", False) or c.get("correct", 0) + c.get("wrong", 0) > 0
        )
        correct = sum(c.get("correct", 0) for c in cards)
        wrong = sum(c.get("wrong", 0) for c in cards)
        answered = correct + wrong
        benar_pct = round(correct / answered * 100) if answered else 0
        salah_pct = round(wrong / answered * 100) if answered else 0
        progress = studied / total if total else 0

        ring = self._render_ring_image(
            diameter=104, thickness=11, progress=progress,
            bg_hex=self.BG_CARD, track_hex=self.PURPLE_TRACK,
            fill_hex=self.PURPLE_PRIMARY
        )
        self.fc_ring_label.configure(image=ring)
        self.fc_ring_pct.configure(text=f"{round(progress * 100)}%")
        self.fc_studied_lbl.configure(text=f"{studied} / {total}")
        self.fc_benar_lbl.configure(text=f"{benar_pct}%")
        self.fc_salah_lbl.configure(text=f"{salah_pct}%")
        self.fc_mastered_lbl.configure(text=str(mastered))

                                                                        
                  
                                                                        

    def _build_flashcard_answer_bar(self, show_answer, has_cards):
        for w in self.fc_answer_bar.winfo_children():
            w.destroy()

        if has_cards and show_answer:
            ctk.CTkButton(
                self.fc_answer_bar, text="✕   Salah", height=56, corner_radius=22,
                fg_color="#FCE8EE", hover_color="#FAD6E1",
                text_color=self.PINK_DANGER, font=("Segoe UI", 15, "bold"),
                command=self.answer_flashcard_wrong
            ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
            ctk.CTkButton(
                self.fc_answer_bar, text="✓   Benar", height=56, corner_radius=22,
                fg_color="#E3F6EC", hover_color="#CFEEDD",
                text_color=self.GREEN_ACCENT, font=("Segoe UI", 15, "bold"),
                command=self.answer_flashcard_correct
            ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        else:
            ctk.CTkButton(
                self.fc_answer_bar, text="👁   Lihat Jawaban", height=56,
                corner_radius=22, fg_color=self.BG_PILL, hover_color="#DECFFF",
                text_color=self.PURPLE_DARK, font=("Segoe UI", 15, "bold"),
                state="normal" if has_cards else "disabled",
                command=self.reveal_flashcard
            ).grid(row=0, column=0, columnspan=2, sticky="ew")

    def render_flashcard(self, show_answer=False):
        self.flashcard_answer_visible = show_answer
        items = self.flashcard_items
        has_cards = bool(items)

        if has_cards:
            self.flashcard_index %= len(items)
            card = items[self.flashcard_index]
            self.fc_subject_badge.configure(text=f"  📖  {card.get('subject', 'Umum')}  ")
            self.fc_counter_badge.configure(text=f"{self.flashcard_index + 1} / {len(items)}")
            self.fc_question.configure(text=card.get("question", ""))
            self.fc_answer.configure(
                text=f"✦  {card.get('answer', '')}" if show_answer else ""
            )
        else:
            self.fc_subject_badge.configure(text="  📖  Belum ada deck  ")
            self.fc_counter_badge.configure(text="0 / 0")
            self.fc_question.configure(text="Belum ada flashcard ✨")
            self.fc_answer.configure(text="Buat kartu pertamamu dan mulai belajar!")

        self._build_flashcard_answer_bar(show_answer, has_cards)

        state = "normal" if has_cards else "disabled"
        for btn in (self.fc_prev_btn, self.fc_shuffle_btn, self.fc_next_btn):
            btn.configure(state=state)

        self._update_flashcard_stats()

                                                                        
          
                                                                        

    def reveal_flashcard(self):
        if not self.flashcard_items:
            return
        self.render_flashcard(show_answer=True)

    def next_flashcard(self):
        if not self.flashcard_items:
            return
        self.flashcard_index = (self.flashcard_index + 1) % len(self.flashcard_items)
        self.render_flashcard(show_answer=False)

    def prev_flashcard(self):
        if not self.flashcard_items:
            return
        self.flashcard_index = (self.flashcard_index - 1) % len(self.flashcard_items)
        self.render_flashcard(show_answer=False)

    def shuffle_flashcards(self):
        if not self.flashcard_items:
            return
        import random
        random.shuffle(self.flashcard_items)
        self.flashcard_index = 0
        self.render_flashcard(show_answer=False)

    def answer_flashcard_correct(self):
        if not self.flashcard_items:
            return
        card = self.flashcard_items[self.flashcard_index]
        self._flashcard_save_fields(
            card, mastered=True, correct=card.get("correct", 0) + 1
        )
        self.next_flashcard()

    def answer_flashcard_wrong(self):
        if not self.flashcard_items:
            return
        card = self.flashcard_items[self.flashcard_index]
        self._flashcard_save_fields(
            card, mastered=False, wrong=card.get("wrong", 0) + 1
        )
        self.next_flashcard()

                                                                        
                    
                                                                        

    def create_flashcard(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Buat Flashcard")
        modal.geometry("460x540")
        modal.resizable(False, False)
        modal.configure(fg_color=self.BG_CARD)
        modal.transient(self)
        modal.grab_set()

        ctk.CTkLabel(
            modal, text="✨  Buat Flashcard Baru", font=("Segoe UI", 20, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24, pady=(20, 10))

        subjects = self.accounts.current_user.subjects or ["Umum"]
        subject_opt = ctk.CTkOptionMenu(
            modal, values=subjects, width=412, height=36, corner_radius=12,
            fg_color=self.BG_SOFT, button_color="#DFD0FF",
            text_color=self.TEXT_DARK, font=("Segoe UI", 12, "bold")
        )
        subject_opt.set(subjects[0])
        subject_opt.pack(padx=24, pady=(0, 10))

        ctk.CTkLabel(
            modal, text="Pertanyaan", font=("Segoe UI", 12, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24)
        q_box = ctk.CTkTextbox(
            modal, width=412, height=95, corner_radius=14, fg_color="#FAF7FF",
            border_width=1, border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK, font=("Segoe UI", 13), wrap="word"
        )
        q_box.pack(padx=24, pady=(4, 10))

        ctk.CTkLabel(
            modal, text="Jawaban", font=("Segoe UI", 12, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=24)
        a_box = ctk.CTkTextbox(
            modal, width=412, height=95, corner_radius=14, fg_color="#FAF7FF",
            border_width=1, border_color=self.BORDER_SOFT,
            text_color=self.TEXT_DARK, font=("Segoe UI", 13), wrap="word"
        )
        a_box.pack(padx=24, pady=(4, 14))

        def save_card():
            question = q_box.get("1.0", "end").strip()
            answer = a_box.get("1.0", "end").strip()
            if not question or not answer:
                messagebox.showwarning(
                    "Data belum lengkap", "Pertanyaan dan jawaban harus diisi.", parent=modal
                )
                return
            all_cards = self.dm.load_flashcards()
            all_cards.append({
                "card_id": f"F{uuid.uuid4().hex[:10]}",
                "user_id": self.accounts.current_user.user_id,
                "subject": subject_opt.get(),
                "question": question,
                "answer": answer,
                "mastered": False,
                "correct": 0,
                "wrong": 0,
            })
            self.dm.save_flashcards(all_cards)
            modal.destroy()
            self.show_flashcard()

                                                 
        def generate_cards():
            subject = subject_opt.get()
            user = self.accounts.current_user
            level = user.get_profile().get("education_level") or "Umum"
            user_id = user.user_id

            ai_button.configure(state="disabled", text="Menyiapkan kartu...")

                                                             
            def worker():
                cards = self.ai_generator.generate_flashcards(user_id, subject, level, 5)
                error = self.ai_generator.last_error

                def finish():
                    if not modal.winfo_exists():
                        return                                 
                    if not cards:
                        ai_button.configure(state="normal", text="🤖  Buat 5 Kartu Otomatis (AI)")
                        messagebox.showwarning(
                            "Kartu gagal dibuat", error or "AI tidak memberi hasil.", parent=modal
                        )
                        return
                    all_cards = self.dm.load_flashcards()
                    all_cards.extend(cards)                                      
                    self.dm.save_flashcards(all_cards)
                    modal.destroy()
                    self.show_flashcard()

                try:
                    self.after(0, finish)
                except Exception:
                    pass

            threading.Thread(target=worker, daemon=True).start()

        ai_button = ctk.CTkButton(
            modal, text="🤖  Buat 5 Kartu Otomatis (AI)", height=40, corner_radius=20,
            fg_color="#DFD0FF", hover_color="#CDB8FF", text_color=self.TEXT_DARK,
            font=("Segoe UI", 12, "bold"), command=generate_cards
        )
        ai_button.pack(fill="x", padx=24, pady=(0, 12))

        row = ctk.CTkFrame(modal, fg_color="transparent")
        row.pack(fill="x", padx=24)
        ctk.CTkButton(
            row, text="Batal", width=100, height=38, corner_radius=19,
            fg_color=self.BG_PILL, hover_color="#DECFFF",
            text_color=self.TEXT_DARK, font=("Segoe UI", 12, "bold"),
            command=modal.destroy
        ).pack(side="left")
        ctk.CTkButton(
            row, text="Simpan Kartu", width=160, height=38, corner_radius=19,
            fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF", font=("Segoe UI", 12, "bold"),
            command=save_card
        ).pack(side="right")

                                                                           
                                                                 
                                                           
                                                                           

    DIFFICULTY_OPTIONS = [
        ("easy", "Mudah", "★"),
        ("medium", "Sedang", "☆"),
        ("hard", "Sulit", "☆☆"),
    ]
    AMOUNT_OPTIONS = ["5 Soal", "10 Soal", "15 Soal", "20 Soal"]

    def _quiz_dropdown(self, parent, values, width=420, command=None):
                                                                 
        wrapper = ctk.CTkFrame(
            parent, fg_color=self.BG_CARD, corner_radius=28,
            border_width=2, border_color=self.BORDER_SOFT,
            width=width, height=56
        )
        wrapper.pack_propagate(False)
        menu = ctk.CTkOptionMenu(
            wrapper, values=values, height=44, corner_radius=22,
            fg_color=self.BG_CARD, button_color=self.BG_CARD,
            button_hover_color=self.BG_SOFT, text_color=self.TEXT_DARK,
            dropdown_fg_color=self.BG_CARD, dropdown_text_color=self.TEXT_DARK,
            dropdown_hover_color=self.BG_SOFT,
            font=("Segoe UI", 15), anchor="w",
            dropdown_font=("Segoe UI", 13),
            command=command
        )
        menu.pack(fill="both", expand=True, padx=6, pady=5)
        return wrapper, menu

    def _quiz_form_label(self, parent, icon, text):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(
            box, text=icon, width=34, height=34,
            font=("Segoe UI", 18), text_color=self.PURPLE_PRIMARY
        ).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(
            box, text=text, font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")
        return box

    def _select_quiz_difficulty(self, key):
        self.quiz_difficulty = key
        for diff_key, btn in self.quiz_diff_buttons.items():
            if not btn.winfo_exists():
                continue
            label = next((l for k, l, _ in self.DIFFICULTY_OPTIONS if k == diff_key), "")
            icon = next((i for k, _, i in self.DIFFICULTY_OPTIONS if k == diff_key), "☆")
            if diff_key == key:
                btn.configure(
                    text=f"★  {label}" if icon == "★" else f"{icon}  {label}",
                    fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
                    text_color="#FFFFFF"
                )
            else:
                btn.configure(
                    text=f"{icon}  {label}",
                    fg_color="#F1EAFF", hover_color="#E4D7FF",
                    text_color=self.TEXT_DARK
                )

    def show_quiz(self):
        if not self.is_feature_unlocked("Quiz"):
            self._highlight_nav("quiz")
            self.show_locked_feature("Quiz")
            return
        if hasattr(self, "sidebar") and self.sidebar.winfo_exists():
            self.sidebar.grid(row=0, column=0, sticky="nsew")
        self._highlight_nav("quiz")
        self.clear_content()
        self._quiz_locked = False

        outer = ctk.CTkFrame(self.content, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=26, pady=(20, 22))

                                                  
        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            header, text="📋", width=76, height=76, corner_radius=26,
            fg_color=self.PURPLE_PRIMARY, text_color="#FFFFFF",
            font=("Segoe UI", 34)
        ).pack(side="left", padx=(8, 18))

        head_text = ctk.CTkFrame(header, fg_color="transparent")
        head_text.pack(side="left")
        ctk.CTkLabel(
            head_text, text="Quiz", font=("Segoe UI", 38, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(anchor="w")
        ctk.CTkLabel(
            head_text, text="Uji pemahamanmu dengan kuis interaktif! ✨",
            font=("Segoe UI", 15), text_color=self.TEXT_DARK
        ).pack(anchor="w")

        ctk.CTkLabel(
            header, text="✦  ✦", font=("Segoe UI", 20, "bold"),
            text_color=self.PURPLE_LIGHT
        ).pack(side="right", padx=(0, 24), anchor="n", pady=(6, 0))

                                                       
        card = ctk.CTkFrame(
            outer, fg_color=self.BG_CARD, corner_radius=32,
            border_width=1, border_color=self.BORDER_SOFT
        )
        card.pack(fill="both", expand=True)

                     
        banner = ctk.CTkFrame(card, fg_color="#F6F1FF", corner_radius=20, height=64)
        banner.pack(fill="x", padx=26, pady=(24, 10))
        banner.pack_propagate(False)
        banner_inner = ctk.CTkFrame(banner, fg_color="transparent")
        banner_inner.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            banner_inner, text="i", width=30, height=30, corner_radius=15,
            fg_color=self.PURPLE_PRIMARY, text_color="#FFFFFF",
            font=("Segoe UI", 15, "bold")
        ).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            banner_inner,
            text="Soal dibuat otomatis oleh AI Gemini sesuai mata pelajaran dan jenjangmu. "
                 "Tingkat kesulitan menyesuaikan hasil quiz sebelumnya.",
            font=("Segoe UI", 13), text_color=self.TEXT_DARK
        ).pack(side="left")

                                                
        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(anchor="w", padx=40, pady=(22, 0))
        form.grid_columnconfigure(0, minsize=250)

                                       
        self._quiz_form_label(form, "📖", "Pilih Mata Pelajaran:").grid(
            row=0, column=0, sticky="w", pady=12
        )
        subjects = list(self.accounts.current_user.subjects or [])
        quiz_subjects = list(dict.fromkeys(
            subjects + ["General Knowledge", "Mathematics", "Science",
                        "Geography", "History", "Computer Science"]
        ))
        subj_wrap, self.quiz_subject_option = self._quiz_dropdown(form, quiz_subjects, width=430)
        self.quiz_subject_option.set(quiz_subjects[0])
        subj_wrap.grid(row=0, column=1, sticky="w", pady=12)

                                                                            
        user_results = [
            r for r in self.dm.load_quiz_results()
            if r.get("user_id") == self.accounts.current_user.user_id
        ]
        scores = [r.get("percent", 0) for r in user_results[-5:]]
        recommended = ProgressManager(quiz_scores=scores).get_next_difficulty()
        if recommended not in ("easy", "medium", "hard"):
            recommended = "easy"
        self.quiz_difficulty = recommended

        self._quiz_form_label(form, "📶", "Tingkat Kesulitan:").grid(
            row=1, column=0, sticky="w", pady=12
        )
        pill_row = ctk.CTkFrame(form, fg_color="transparent")
        pill_row.grid(row=1, column=1, sticky="w", pady=12)
        self.quiz_diff_buttons = {}
        for key, label, icon in self.DIFFICULTY_OPTIONS:
            btn = ctk.CTkButton(
                pill_row, text=f"{icon}  {label}", width=130, height=54,
                corner_radius=27, font=("Segoe UI", 15, "bold"),
                fg_color="#F1EAFF", hover_color="#E4D7FF",
                text_color=self.TEXT_DARK,
                command=lambda k=key: self._select_quiz_difficulty(k)
            )
            btn.pack(side="left", padx=(0, 12))
            self.quiz_diff_buttons[key] = btn
        self._select_quiz_difficulty(self.quiz_difficulty)

                              
        self._quiz_form_label(form, "❓", "Jumlah Soal:").grid(
            row=2, column=0, sticky="w", pady=12
        )
        amt_wrap, self.quiz_amount_option = self._quiz_dropdown(form, self.AMOUNT_OPTIONS, width=430)
        self.quiz_amount_option.set(f"{self.quiz_amount} Soal" if f"{self.quiz_amount} Soal" in self.AMOUNT_OPTIONS else "5 Soal")
        amt_wrap.grid(row=2, column=1, sticky="w", pady=12)

                     
        action_row = ctk.CTkFrame(card, fg_color="transparent")
        action_row.pack(anchor="w", padx=(110, 0), pady=(20, 0))

        ctk.CTkButton(
            action_row, text="▶   Mulai Quiz", width=250, height=62,
            corner_radius=31, fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
            font=("Segoe UI", 18, "bold"), command=self.start_quiz
        ).pack(side="left", padx=(0, 22))

        ctk.CTkButton(
            action_row, text="🔄   Lihat Riwayat Quiz", width=270, height=62,
            corner_radius=31, fg_color="#F1EAFF", hover_color="#E4D7FF",
            text_color=self.PURPLE_DARK, font=("Segoe UI", 17, "bold"),
            command=self.show_quiz_history
        ).pack(side="left")

                                                                
        mascot = self._mascot_image(300)
        if mascot:
            ctk.CTkLabel(card, text="", image=mascot, fg_color=self.BG_CARD).place(
                relx=1.0, rely=1.0, anchor="se", x=-18, y=-14
            )
        else:
                                                                  
            fallback = ctk.CTkFrame(card, fg_color="transparent")
            fallback.place(relx=1.0, rely=1.0, anchor="se", x=-24, y=-16)
            ctk.CTkLabel(
                fallback, text="Semangat\nbelajarnya! 💜", height=84, width=190,
                corner_radius=30, fg_color="#F1EAFF",
                font=("Segoe UI", 17, "bold"), text_color=self.PURPLE_DARK
            ).pack(pady=(0, 6))
            cat_fb = self._cat_image((220, 146))
            if cat_fb:
                ctk.CTkLabel(fallback, text="", image=cat_fb).pack()

                                                                        
                      
                                                                        

    def start_quiz(self):
                                                    
        if self._quiz_loading:
            return

        subject = self.quiz_subject_option.get()
        try:
            self.quiz_amount = int(self.quiz_amount_option.get().split()[0])
        except (ValueError, IndexError):
            self.quiz_amount = 5

                                                                         
        profile = self.accounts.current_user.get_profile()
        level = profile.get("education_level") or "Umum"
        difficulty = self.quiz_difficulty
        amount = self.quiz_amount

        self._quiz_loading = True
        self.configure(cursor="watch")                          

                                                            
                                                          
        def worker():
                             
            questions = self.ai_generator.get_questions(subject, level, amount, difficulty)
            ai_error = self.ai_generator.last_error
                                                                        
            if not questions:
                questions = self.question_api.get_questions(
                    subject, amount=amount, difficulty=difficulty
                )

            def finish():
                self._quiz_loading = False
                self.configure(cursor="")
                self._open_quiz_with(questions, subject, ai_error)

            try:
                self.after(0, finish)                                                
            except Exception:
                pass                                  

        threading.Thread(target=worker, daemon=True).start()

    def _open_quiz_with(self, questions, subject, ai_error=""):
                                                                             
        if not questions:
            message = "Soal belum bisa dibuat."
            if ai_error:
                message += "\n\nPenyebab AI: " + ai_error
            message += "\n\nBank soal cadangan (Open Trivia) juga tidak mendukung mata pelajaran ini."
            messagebox.showwarning("Soal belum tersedia", message)
            return
        from ..models.study import ContentQuestion
        self.quiz_difficulty = questions[0].get("difficulty", self.quiz_difficulty)
        self.quiz_questions = [ContentQuestion.from_dict(q) for q in questions]
        self.quiz_index = 0
        self.quiz_score = 0
        self.quiz_subject = subject
        self.show_quiz_play()

    def show_quiz_play(self):
                                                                         
        self.clear_content()
        self._quiz_locked = False

        outer = ctk.CTkFrame(self.content, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=26, pady=(20, 22))

        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            header, text="←", width=44, height=44, corner_radius=22,
            fg_color=self.BG_CARD, hover_color=self.BG_PILL,
            text_color=self.TEXT_DARK, font=("Segoe UI", 18, "bold"),
            command=self._leave_quiz_play
        ).pack(side="left", padx=(4, 14))

        head_text = ctk.CTkFrame(header, fg_color="transparent")
        head_text.pack(side="left")
        ctk.CTkLabel(
            head_text, text="Quiz", font=("Segoe UI", 30, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(anchor="w")
        ctk.CTkLabel(
            head_text,
            text=f"{self.quiz_subject}  •  Kesulitan: {str(self.quiz_difficulty).title()}",
            font=("Segoe UI", 13), text_color=self.TEXT_MUTED
        ).pack(anchor="w")

        card = ctk.CTkFrame(
            outer, fg_color=self.BG_CARD, corner_radius=32,
            border_width=1, border_color=self.BORDER_SOFT
        )
        card.pack(fill="both", expand=True)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=36, pady=(26, 8))
        self.quiz_counter_label = ctk.CTkLabel(
            top, text="", height=34, corner_radius=17,
            fg_color=self.BG_PILL, text_color=self.PURPLE_DARK,
            font=("Segoe UI", 13, "bold")
        )
        self.quiz_counter_label.pack(side="left")
        self.quiz_score_label = ctk.CTkLabel(
            top, text="", font=("Segoe UI", 13, "bold"),
            text_color=self.GREEN_ACCENT
        )
        self.quiz_score_label.pack(side="right")

        self.quiz_progress_bar = ctk.CTkProgressBar(
            card, height=10, corner_radius=6,
            progress_color=self.PURPLE_PRIMARY, fg_color=self.PURPLE_TRACK
        )
        self.quiz_progress_bar.pack(fill="x", padx=36, pady=(0, 18))
        self.quiz_progress_bar.set(0)

        self.quiz_question_label = ctk.CTkLabel(
            card, text="", wraplength=760, justify="left", anchor="w",
            font=("Segoe UI", 20, "bold"), text_color=self.TEXT_DARK
        )
        self.quiz_question_label.pack(fill="x", padx=40, pady=(4, 14))

        self.quiz_choice_var = ctk.StringVar(value="")
        self.quiz_choices_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.quiz_choices_frame.pack(fill="x", padx=40)

        self.quiz_feedback = ctk.CTkLabel(
            card, text="", font=("Segoe UI", 15, "bold"),
            text_color=self.PURPLE_PRIMARY, wraplength=760, justify="left"
        )
        self.quiz_feedback.pack(anchor="w", padx=40, pady=(14, 4))

        self.quiz_action_row = ctk.CTkFrame(card, fg_color="transparent")
        self.quiz_action_row.pack(anchor="w", padx=40, pady=(6, 0))
        self.quiz_submit_button = ctk.CTkButton(
            self.quiz_action_row, text="Jawab", width=200, height=52,
            corner_radius=26, fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
            font=("Segoe UI", 16, "bold"), command=self.submit_quiz_answer
        )
        self.quiz_submit_button.pack(side="left")

        self.render_quiz_question()

    def _leave_quiz_play(self):
        if (self.quiz_questions and self.quiz_index < len(self.quiz_questions)
                and not messagebox.askyesno(
                    "Keluar dari quiz",
                    "Quiz belum selesai. Yakin ingin keluar? Progres quiz ini tidak akan disimpan.",
                    parent=self)):
            return
        self.show_quiz()

    def render_quiz_question(self):
        if not hasattr(self, "quiz_question_label") or not self.quiz_question_label.winfo_exists():
            return
        if self.quiz_index >= len(self.quiz_questions):
            return

        self._quiz_locked = False
        question = self.quiz_questions[self.quiz_index]
        total = len(self.quiz_questions)

        self.quiz_counter_label.configure(text=f"  Soal {self.quiz_index + 1} / {total}  ")
        self.quiz_score_label.configure(text=f"Skor: {self.quiz_score}")
        self.quiz_progress_bar.set(self.quiz_index / max(1, total))
        self.quiz_question_label.configure(text=question.get_question())
        self.quiz_feedback.configure(text="", text_color=self.PURPLE_PRIMARY)

        for widget in self.quiz_choices_frame.winfo_children():
            widget.destroy()
        self.quiz_choice_var.set("")

        for i, option in enumerate(question.options):
            row = ctk.CTkFrame(
                self.quiz_choices_frame, fg_color="#F7F2FF", corner_radius=18,
                border_width=1, border_color=self.BORDER_SOFT
            )
            row.pack(fill="x", pady=5)
            ctk.CTkRadioButton(
                row, text=f"{chr(65 + i)}.  {option}",
                variable=self.quiz_choice_var, value=str(option),
                font=("Segoe UI", 14), text_color=self.TEXT_DARK,
                fg_color=self.PURPLE_PRIMARY, hover_color=self.PURPLE_DARK,
                border_color=self.PURPLE_LIGHT
            ).pack(anchor="w", padx=18, pady=13)

        self.quiz_submit_button.configure(
            text="Jawab", state="normal",
            command=self.submit_quiz_answer
        )

    def submit_quiz_answer(self):
        if self._quiz_locked:
            return
        answer = self.quiz_choice_var.get()
        if not answer:
            messagebox.showinfo("Pilih jawaban", "Pilih salah satu jawaban terlebih dahulu.", parent=self)
            return

        self._quiz_locked = True
        self.quiz_submit_button.configure(state="disabled")

        question = self.quiz_questions[self.quiz_index]
        if question.check_answer(answer):
            self.quiz_score += 1
            self.quiz_feedback.configure(text="✨ Benar! Kerja bagus!", text_color=self.GREEN_ACCENT)
        else:
            self.quiz_feedback.configure(
                text=f"Belum tepat. Jawaban yang benar: {question.correct_answer}",
                text_color=self.PINK_DANGER
            )
        self.quiz_score_label.configure(text=f"Skor: {self.quiz_score}")

        self.quiz_index += 1
        total = len(self.quiz_questions)
        self.quiz_progress_bar.set(self.quiz_index / max(1, total))

        if self.quiz_index >= total:
            percent = round(self.quiz_score / total * 100)
            results = self.dm.load_quiz_results()
            results.append({
                "user_id": self.accounts.current_user.user_id,
                "subject": self.quiz_subject,
                "score": self.quiz_score,
                "total": total,
                "percent": percent,
                "difficulty": self.quiz_difficulty,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            self.dm.save_quiz_results(results)
            self.after(900, lambda: self._show_quiz_result(percent))
        else:
            self.after(900, self.render_quiz_question)

    def _show_quiz_result(self, percent):
        if not hasattr(self, "quiz_question_label") or not self.quiz_question_label.winfo_exists():
            return
        total = len(self.quiz_questions)
        for widget in self.quiz_choices_frame.winfo_children():
            widget.destroy()

        if percent >= 80:
            message = "Luar biasa! Pertahankan semangat belajarmu! 🎉"
        elif percent >= 50:
            message = "Bagus! Sedikit lagi kamu akan menguasainya. 💪"
        else:
            message = "Jangan menyerah, ulangi lagi dan kamu pasti bisa! 💜"

        self.quiz_question_label.configure(
            text=f"Quiz selesai!\nSkor: {self.quiz_score}/{total} ({percent}%)"
        )
        self.quiz_feedback.configure(text=message, text_color=self.PURPLE_PRIMARY)
        self.quiz_progress_bar.set(1)

        self.quiz_submit_button.destroy()
        ctk.CTkButton(
            self.quiz_action_row, text="Kembali ke Quiz", width=200, height=52,
            corner_radius=26, fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
            font=("Segoe UI", 15, "bold"), command=self.show_quiz
        ).pack(side="left", padx=(0, 14))
        ctk.CTkButton(
            self.quiz_action_row, text="Lihat Riwayat", width=200, height=52,
            corner_radius=26, fg_color="#F1EAFF", hover_color="#E4D7FF",
            text_color=self.PURPLE_DARK, font=("Segoe UI", 15, "bold"),
            command=self.show_quiz_history
        ).pack(side="left")
        self.quiz_questions = []

    def show_quiz_history(self):
        self.clear_content()
        self._highlight_nav("quiz")

        outer = ctk.CTkFrame(self.content, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=26, pady=(20, 22))

        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))
        ctk.CTkButton(
            header, text="←", width=44, height=44, corner_radius=22,
            fg_color=self.BG_CARD, hover_color=self.BG_PILL,
            text_color=self.TEXT_DARK, font=("Segoe UI", 18, "bold"),
            command=self.show_quiz
        ).pack(side="left", padx=(4, 14))
        ctk.CTkLabel(
            header, text="Riwayat Quiz", font=("Segoe UI", 30, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(side="left")

        card = ctk.CTkFrame(
            outer, fg_color=self.BG_CARD, corner_radius=32,
            border_width=1, border_color=self.BORDER_SOFT
        )
        card.pack(fill="both", expand=True)

        results = [r for r in self.dm.load_quiz_results() if r.get("user_id") == self.accounts.current_user.user_id]
        box = ctk.CTkTextbox(card, height=500, fg_color="#FAF7FF", text_color=self.TEXT_DARK, corner_radius=16)
        box.pack(fill="both", expand=True, padx=26, pady=22)
        if not results:
            box.insert("end", "Belum ada hasil quiz. Mulai quiz untuk melihat perkembanganmu di sini.")
        else:
            for item in reversed(results[-30:]):
                box.insert(
                    "end",
                    f"{item.get('created_at', '-')}\n"
                    f"Mata pelajaran: {item.get('subject', '-')}\n"
                    f"Skor: {item.get('score', 0)}/{item.get('total', 0)} ({item.get('percent', 0)}%)\n"
                    f"Kesulitan: {str(item.get('difficulty', '-')).title()}\n"
                    + "─" * 48 + "\n\n"
                )
        box.configure(state="disabled")

                                                                           
           
                                                                           

    def show_quick_notes(self):
                                                                            
        self.clear_content()
        card = ctk.CTkScrollableFrame(
            self.content,
            fg_color=self.BG_CARD,
            corner_radius=24,
            border_width=1,
            border_color=self.BORDER_SOFT,
            scrollbar_button_color="#DFD2FA",
            scrollbar_button_hover_color="#C9B3F5"
        )
        card.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=24
        )

        ctk.CTkLabel(
            card, text="📄  Quick Notes", font=("Segoe UI", 26, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=26, pady=(22, 10))

        self.quick_note_input = ctk.CTkTextbox(
            card, height=105, fg_color="#FAF7FF", text_color=self.TEXT_DARK,
            corner_radius=16, border_width=1, border_color=self.BORDER_SOFT
        )
        self.quick_note_input.pack(fill="x", padx=26, pady=8)
        ctk.CTkButton(
            card, text="Simpan Catatan", fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, corner_radius=20,
            command=self.save_quick_note
        ).pack(anchor="w", padx=26, pady=(4, 10))

                                                 
        ctk.CTkLabel(
            card, text="Catatan Pribadi", font=("Segoe UI", 15, "bold"),
            text_color=self.TEXT_DARK
        ).pack(anchor="w", padx=26, pady=(4, 4))
        self.quick_note_display = ctk.CTkTextbox(
            card, height=115, fg_color="#FAF7FF", text_color=self.TEXT_DARK,
            corner_radius=16
        )
        self.quick_note_display.pack(fill="x", padx=26, pady=(4, 10))
        self.load_quick_notes()

                                                                         
        shared_header = ctk.CTkFrame(card, fg_color="transparent")
        shared_header.pack(fill="x", padx=26, pady=(4, 5))
        ctk.CTkLabel(
            shared_header, text="🌐  Shared Notes", font=("Segoe UI", 17, "bold"),
            text_color=self.TEXT_DARK
        ).pack(side="left")
        ctk.CTkLabel(
            shared_header, text="Catatan JPG yang dibagikan oleh komunitas",
            font=("Segoe UI", 11), text_color=self.TEXT_MUTED
        ).pack(side="left", padx=10)
        ctk.CTkButton(
            shared_header, text="＋ Bagikan Catatan JPG", width=175, height=34,
            corner_radius=17, fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK, text_color="#FFFFFF",
            font=("Segoe UI", 11, "bold"),
            command=self._share_jpg_note
        ).pack(side="right")

        self.shared_notes_feed = ctk.CTkScrollableFrame(
            card,
            height=420,
            fg_color="#FAF8FF",
            corner_radius=16,
            scrollbar_button_color="#C9B3F5",
            scrollbar_button_hover_color=self.PURPLE_PRIMARY
        )

        self.shared_notes_feed.pack(
            fill="x",
            expand=False,
            padx=22,
            pady=(5, 22)
        )
        self.load_shared_notes()

    def load_shared_notes(self):
                                                        
        if not hasattr(self, "shared_notes_feed") or not self.shared_notes_feed.winfo_exists():
            return
        for widget in self.shared_notes_feed.winfo_children():
            widget.destroy()

        try:
            notes = self.community.view_shared_notes() or []
        except (AttributeError, TypeError):
            notes = []

        normalized = []
        for item in notes:
            if isinstance(item, dict):
                note = dict(item)
            elif hasattr(item, "to_dict") and callable(item.to_dict):
                note = item.to_dict()
            else:
                continue
            normalized.append(note)

        if not normalized:
            ctk.CTkLabel(
                self.shared_notes_feed,
                text="Belum ada Shared Notes. Klik ‘Bagikan Catatan JPG’ untuk mengunggah catatanmu! ✨",
                font=("Segoe UI", 12), text_color=self.TEXT_MUTED
            ).pack(anchor="w", padx=8, pady=16)
            return

        for note in normalized:
            note_id = note.get("post_id")
            author = note.get("author", "User")
            created_at = note.get("created_at", "")
            content = note.get("content", "") or note.get("title", "")
            note_card = ctk.CTkFrame(
                self.shared_notes_feed, fg_color="#F7F3FF", corner_radius=16,
                border_width=1, border_color=self.BORDER_SOFT
            )
            note_card.pack(fill="x", padx=3, pady=5)
            top = ctk.CTkFrame(note_card, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(11, 4))
            ctk.CTkLabel(
                top, text=f"📝  {author}", font=("Segoe UI", 12, "bold"),
                text_color=self.TEXT_DARK
            ).pack(side="left")
            ctk.CTkLabel(
                top, text=created_at, font=("Segoe UI", 10),
                text_color=self.TEXT_MUTED
            ).pack(side="right")
            if note.get("title"):
                ctk.CTkLabel(
                    note_card, text=note.get("title"), font=("Segoe UI", 14, "bold"),
                    text_color=self.TEXT_DARK, anchor="w"
                ).pack(fill="x", padx=16, pady=(3, 5))
            if note.get("subject"):
                ctk.CTkLabel(
                    note_card, text=f"Mata pelajaran: {note.get('subject')}",
                    font=("Segoe UI", 10), text_color=self.TEXT_MUTED, anchor="w"
                ).pack(fill="x", padx=16, pady=(0, 5))
            if content:
                ctk.CTkLabel(
                    note_card, text=content, font=("Segoe UI", 12),
                    text_color=self.TEXT_DARK, wraplength=900,
                    justify="left", anchor="w"
                ).pack(fill="x", padx=16, pady=(3, 9))

                                                                          
            image_path = note.get("image_path") or ""
            if image_path:
                filename = image_path.replace("\\", "/").split("/")[-1]

                image_path = str(
                    Path(__file__).resolve().parents[2]
                    / "magerless_data"
                    / "shared_notes"
                    / filename
                )
            if image_path and os.path.isfile(image_path):
                try:
                    with Image.open(image_path) as source_image:
                        preview = source_image.convert("RGB")
                    preview.thumbnail((760, 620))
                    shared_image = ctk.CTkImage(
                        light_image=preview, dark_image=preview,
                        size=preview.size
                    )
                    image_label = ctk.CTkLabel(note_card, text="", image=shared_image)
                    image_label.pack(anchor="w", padx=16, pady=(4, 12))
                    image_label.image = shared_image                          
                except Exception as exc:
                    ctk.CTkLabel(
                        note_card, text=f"Gambar tidak dapat dibuka: {exc}",
                        text_color="#C0392B", font=("Segoe UI", 10)
                    ).pack(anchor="w", padx=16, pady=6)
            elif image_path:
                ctk.CTkLabel(
                    note_card, text="File gambar tidak ditemukan di perangkat ini.",
                    text_color="#C0392B", font=("Segoe UI", 10)
                ).pack(anchor="w", padx=16, pady=6)

            current_user = self.accounts.current_user
            if current_user is not None and str(note.get("user_id")) == str(current_user.user_id):
                ctk.CTkButton(
                    note_card, text="🗑 Hapus", width=78, height=27,
                    corner_radius=13, fg_color="#D9534F",
                    hover_color="#B93D39", text_color="#FFFFFF",
                    font=("Segoe UI", 10, "bold"),
                    command=lambda pid=note_id: self._delete_shared_note_from_notes(pid)
                ).pack(anchor="e", padx=12, pady=(0, 10))

    def _share_jpg_note(self):
                                                                                       
        user = self.accounts.current_user
        if user is None:
            messagebox.showwarning("Login diperlukan", "Silakan login terlebih dahulu.", parent=self)
            return

        selected_file = filedialog.askopenfilename(
            parent=self,
            title="Pilih gambar catatan",
            filetypes=[("Gambar JPG/JPEG", "*.jpg *.jpeg"), ("Semua file", "*.*")]
        )
        if not selected_file:
            return

        title = simpledialog.askstring(
            "Judul Catatan", "Masukkan judul catatan:", parent=self
        )
        if title is None:
            return
        title = title.strip()
        if not title:
            messagebox.showwarning("Judul kosong", "Judul catatan harus diisi.", parent=self)
            return

        subject = simpledialog.askstring(
            "Mata Pelajaran", "Masukkan mata pelajaran:", parent=self
        )
        if subject is None:
            return
        subject = subject.strip() or "Umum"

        try:
                                                                             
                                                                           
            data_dir = Path(__file__).resolve().parents[2] / "magerless_data" / "shared_notes"
            data_dir.mkdir(parents=True, exist_ok=True)
            extension = Path(selected_file).suffix.lower()
            if extension not in (".jpg", ".jpeg"):
                messagebox.showwarning("Format tidak didukung", "Pilih file JPG atau JPEG.", parent=self)
                return
            stored_path = data_dir / f"shared_{uuid.uuid4().hex}{extension}"
            shutil.copy2(selected_file, stored_path)

            self.community.share_note(
                user,
                title,
                subject,
                "",
                f"magerless_data/shared_notes/{stored_path.name}"
            )
            self.load_shared_notes()
            messagebox.showinfo("Berhasil", "Catatan JPG berhasil dibagikan ke Shared Notes!", parent=self)
        except Exception as exc:
            messagebox.showerror("Gagal membagikan", f"Catatan gagal dibagikan: {exc}", parent=self)

    def _delete_shared_note_from_notes(self, post_id):
        current_user = self.accounts.current_user
        if current_user is None:
            messagebox.showerror("Gagal", "Silakan login terlebih dahulu.", parent=self)
            return
        if not messagebox.askyesno(
            "Hapus Shared Note", "Yakin ingin menghapus Shared Note ini?", parent=self
        ):
            return
        try:
            normalized_id = int(post_id)
        except (TypeError, ValueError):
            normalized_id = post_id
        success = self.community.delete_shared_note(normalized_id, current_user)
        if success:
            self.load_shared_notes()
            messagebox.showinfo("Berhasil", "Shared Note berhasil dihapus.", parent=self)
        else:
            messagebox.showerror(
                "Gagal menghapus", "Catatan tidak ditemukan atau kamu bukan pemiliknya.", parent=self
            )

    def save_quick_note(self):
        content = self.quick_note_input.get("1.0", "end").strip()
        if not content:
            messagebox.showwarning("Catatan kosong", "Tulis catatan terlebih dahulu.")
            return
        notes = self.dm.load_notes()
        note = QuickNote(f"N{uuid.uuid4().hex[:10]}", self.accounts.current_user.user_id, "manual")
        note.create_note(content)
        notes.append(note.to_dict())
        self.dm.save_notes(notes)
        self.quick_note_input.delete("1.0", "end")
        self.load_quick_notes()

    def load_quick_notes(self):
        notes = [n for n in self.dm.load_notes() if n.get("user_id") == self.accounts.current_user.user_id]
        self.quick_note_display.configure(state="normal")
        self.quick_note_display.delete("1.0", "end")
        for note in reversed(notes):
            self.quick_note_display.insert("end", f"{note.get('created_at', '')}\n{note.get('content', '')}\n\n{'─'*45}\n")
        self.quick_note_display.configure(state="disabled")

    def show_chat(self):
                                                                 
        self.clear_content()
        self._highlight_nav("chat")

                          
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        page.pack(fill="both", expand=True, padx=24, pady=18)

                
        header = ctk.CTkFrame(
            page, fg_color="transparent"
        )
        header.pack(fill="x", pady=(0, 14))

        title_group = ctk.CTkFrame(header, fg_color="transparent")
        title_group.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_group,
            text="✨  AI Study Companion",
            font=("Segoe UI", 27, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_group,
            text="Ask anything, get help with your study, and stay on track!",
            font=("Segoe UI", 12),
            text_color=self.TEXT_MUTED
        ).pack(anchor="w", pady=(3, 0))

        status = ctk.CTkLabel(
            header,
            text="●  Online",
            fg_color="#F0E9FF",
            text_color=self.GREEN_ACCENT,
            corner_radius=18,
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=9
        )
        status.pack(side="right", padx=(8, 2))

                          
        card = ctk.CTkFrame(
            page,
            fg_color=self.BG_CARD,
            corner_radius=26,
            border_width=1,
            border_color=self.BORDER_SOFT
        )
        card.pack(fill="both", expand=True)

                         
        welcome = ctk.CTkFrame(
            card, fg_color="#F1E9FF", corner_radius=18
        )
        welcome.pack(fill="x", padx=18, pady=(16, 10))

        ctk.CTkLabel(
            welcome,
            text="💡",
            font=("Segoe UI Emoji", 22),
            text_color=self.PURPLE_PRIMARY
        ).pack(side="left", padx=(16, 10), pady=12)

        ctk.CTkLabel(
            welcome,
            text=(
                "MagerLess: Hai! Aku siap menemani belajarmu. "
                "Ceritakan materi, target, atau kendala yang sedang kamu hadapi."
            ),
            font=("Segoe UI", 12),
            text_color=self.TEXT_DARK,
            justify="left",
            anchor="w",
            wraplength=900
        ).pack(side="left", fill="x", expand=True, padx=(0, 14), pady=12)

                                           
        self.chat_empty_state = ctk.CTkFrame(
            card, fg_color="#FFFEFF", corner_radius=18
        )
        self.chat_empty_state.pack(
            fill="both", expand=True, padx=18, pady=(0, 12)
        )

        cat = self._cat_image((210, 140))
        if cat:
            ctk.CTkLabel(
                self.chat_empty_state, text="", image=cat
            ).pack(pady=(22, 4))

        ctk.CTkLabel(
            self.chat_empty_state,
            text="Ada yang bisa MagerLess bantu?",
            font=("Segoe UI", 20, "bold"),
            text_color=self.PURPLE_DARK
        ).pack(pady=(4, 5))

        ctk.CTkLabel(
            self.chat_empty_state,
            text="Tanyakan apa saja seputar belajar, tugas, atau hal lainnya. 💜",
            font=("Segoe UI", 12),
            text_color=self.TEXT_MUTED
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            self.chat_empty_state,
            text="Pilih ide di bawah atau langsung tulis pesanmu.",
            font=("Segoe UI", 10),
            text_color=self.TEXT_MUTED
        ).pack(pady=(0, 18))

                                                                  
        self.chat_messages = ctk.CTkScrollableFrame(
            card,
            fg_color="#FFFEFF",
            corner_radius=18,
            border_width=1,
            border_color="#F0E9FA",
            scrollbar_button_color="#D7C4F5",
            scrollbar_button_hover_color=self.PURPLE_LIGHT
        )

                       
        quick_area = ctk.CTkFrame(card, fg_color="transparent")
        quick_area.pack(fill="x", padx=18, pady=(0, 12))
        self.chat_quick_area = quick_area

        ctk.CTkLabel(
            quick_area,
            text="Mulai dengan cepat",
            font=("Segoe UI", 11, "bold"),
            text_color=self.TEXT_MUTED
        ).pack(anchor="w", padx=3, pady=(0, 7))

        quick_row = ctk.CTkFrame(quick_area, fg_color="transparent")
        quick_row.pack(fill="x")

        quick_actions = [
            ("✦  Ringkasan materi", "Bantu aku membuat ringkasan materi tentang "),
            ("▤  Buat rangkuman", "Buatkan rangkuman yang mudah dipahami tentang "),
            ("?  Latihan soal", "Buatkan latihan soal tentang "),
            ("▥  Tips belajar", "Berikan tips belajar yang efektif untuk memahami ")
        ]

        for label, prompt in quick_actions:
            ctk.CTkButton(
                quick_row,
                text=label,
                height=36,
                corner_radius=18,
                fg_color="#F2EBFF",
                hover_color="#E5D7FF",
                text_color=self.PURPLE_DARK,
                font=("Segoe UI", 10, "bold"),
                command=lambda p=prompt: self._use_chat_quick_action(p)
            ).pack(side="left", padx=(0, 7), pady=2)

                     
        bottom = ctk.CTkFrame(card, fg_color="transparent")
        bottom.pack(fill="x", padx=18, pady=(0, 17))

        input_shell = ctk.CTkFrame(
            bottom,
            fg_color="#FFFFFF",
            corner_radius=22,
            border_width=1,
            border_color="#DCCBFA"
        )
        input_shell.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkLabel(
            input_shell,
            text="✦",
            font=("Segoe UI", 18, "bold"),
            text_color=self.PURPLE_LIGHT
        ).pack(side="left", padx=(15, 7), pady=8)

        self.chat_input = ctk.CTkEntry(
            input_shell,
            height=43,
            corner_radius=18,
            border_width=0,
            fg_color="transparent",
            text_color=self.TEXT_DARK,
            placeholder_text="Tulis pesan..."
        )
        self.chat_input.pack(
            side="left", fill="x", expand=True, padx=(0, 12), pady=3
        )
        self.chat_input.bind(
            "<Return>", lambda event: self.send_chat()
        )

        self.chat_send_button = ctk.CTkButton(
            bottom,
            text="➤  Send",
            width=112,
            height=45,
            corner_radius=23,
            fg_color=self.PURPLE_PRIMARY,
            hover_color=self.PURPLE_DARK,
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=self.send_chat
        )
        self.chat_send_button.pack(side="right")

        self.chat_input.focus_set()

    def _use_chat_quick_action(self, prompt):
                                                            
        if not hasattr(self, "chat_input") or not self.chat_input.winfo_exists():
            return
        self.chat_input.delete(0, "end")
        self.chat_input.insert(0, prompt)
        self.chat_input.focus_set()
        self.chat_input.icursor("end")

    def rapikan_teks_ai(self, teks):
                                                                       

                                                                       
                                                                        
           
        hasil = []                                              

                                                                                    
        for baris in teks.split("\n"):
            bersih = baris.strip()                                       

                                                               
            if bersih == "---" or bersih == "***" or bersih == "___":
                hasil.append("")
                continue

                                                                          
            if bersih.startswith("#"):
                bersih = bersih.lstrip("#").strip()
                bersih = bersih.replace("**", "")
                hasil.append(bersih.upper())
                continue

                                                                         
            if bersih.startswith("- ") or bersih.startswith("* "):
                bersih = "\u2022  " + bersih[2:]

                                                   
            bersih = bersih.replace("**", "")
            bersih = bersih.replace("`", "")
            hasil.append(bersih)

                                                   
        teks_rapi = "\n".join(hasil)

                                                         
        while "\n\n\n" in teks_rapi:
            teks_rapi = teks_rapi.replace("\n\n\n", "\n\n")

        return teks_rapi.strip()

    def _add_chat_bubble(self, sender, message, is_user=False):
                                                                    
        if not hasattr(self, "chat_messages") or not self.chat_messages.winfo_exists():
            return None

        row = ctk.CTkFrame(self.chat_messages, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=7)

        bubble_color = "#E9D9FF" if is_user else "#F3F0F8"
        text_color = self.PURPLE_DARK if is_user else self.TEXT_DARK
        bubble = ctk.CTkFrame(
            row, fg_color=bubble_color, corner_radius=18
        )
        bubble.pack(
            side="right" if is_user else "left",
            anchor="e" if is_user else "w",
            padx=(125, 0) if is_user else (0, 125),
            pady=2
        )

        ctk.CTkLabel(
            bubble, text=sender,
            font=("Segoe UI", 10, "bold"),
            text_color=self.PURPLE_PRIMARY if is_user else self.TEXT_MUTED
        ).pack(anchor="w", padx=14, pady=(9, 2))

        ctk.CTkLabel(
            bubble, text=message,
            font=("Segoe UI", 13),
            text_color=text_color,
            justify="left", anchor="w",
            wraplength=520
        ).pack(anchor="w", padx=14, pady=(0, 10))

        self.chat_messages.update_idletasks()
        self.chat_messages._parent_canvas.yview_moveto(1.0)
        return row

    def send_chat(self):
                                                                            
        if getattr(self, "_chat_request_running", False):
            return

        message = self.chat_input.get().strip()
        if not message:
            return

                                                                               
        if hasattr(self, "chat_empty_state") and self.chat_empty_state.winfo_exists():
            self.chat_empty_state.destroy()
            self.chat_messages.pack(
                fill="both", expand=True, padx=18, pady=(0, 12),
                before=self.chat_quick_area
            )

        self.chat_input.delete(0, "end")
        self.chat_input.configure(state="disabled")
        self.chat_send_button.configure(state="disabled", text="Thinking...")
        self._chat_request_running = True

        self._add_chat_bubble("Kamu", message, is_user=True)
        loading_row = self._add_chat_bubble("MagerLess", "Sedang menyiapkan jawaban...")

        def worker():
            try:
                answer = self.chatbot.reply(message)
                error = None
            except Exception as exc:
                answer = None
                error = str(exc)

            def finish():
                self._chat_request_running = False

                if loading_row is not None and loading_row.winfo_exists():
                    loading_row.destroy()

                if hasattr(self, "chat_input") and self.chat_input.winfo_exists():
                    self.chat_input.configure(state="normal")
                    self.chat_input.focus_set()

                if hasattr(self, "chat_send_button") and self.chat_send_button.winfo_exists():
                    self.chat_send_button.configure(state="normal", text="➤  Send")

                if not hasattr(self, "chat_messages") or not self.chat_messages.winfo_exists():
                    return

                if error:
                    self._add_chat_bubble(
                        "MagerLess",
                        f"Maaf, aku belum bisa menjawab. {error}",
                        is_user=False
                    )
                else:
                    answer_rapi = self.rapikan_teks_ai(answer)
                    self._add_chat_bubble("MagerLess", answer_rapi, is_user=False)

            try:
                self.after(0, finish)
            except Exception:
                                                                      
                pass

        threading.Thread(target=worker, daemon=True).start()

    def on_closing(self):
        self.stop_focus_music()
        if self.music_initialized and pygame is not None:
            try:
                pygame.mixer.quit()
            except Exception:
                pass
        self._stop_focus_without_saving()
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.destroy()