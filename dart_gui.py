"""
DART 재무제표 분석 시스템 Pro
- 모던한 UI/UX
- 직관적인 워크플로우
- 프로페셔널 디자인
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from financial_analyzer_complete import DARTFinancialAnalyzer
from datetime import datetime
import os
import keyring
import requests as rq
import zipfile
from io import BytesIO


class ModernButton(tk.Canvas):
    """커스텀 모던 버튼"""
    def __init__(self, parent, text, command, width=120, height=40, 
                 bg_color="#0A84FF", hover_color="#0669CC", text_color="white", **kwargs):
        super().__init__(parent, width=width, height=height, 
                        highlightthickness=0, bg=parent['bg'], **kwargs)
        
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.text = text
        self.disabled = False
        
        # 둥근 사각형 버튼 그리기
        self.rect = self.create_rounded_rect(2, 2, width-2, height-2, 8, fill=bg_color, outline="")
        self.text_id = self.create_text(width//2, height//2, text=text, 
                                       fill=text_color, font=("Segoe UI", 10, "bold"))
        
        # 이벤트 바인딩
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
    
    def create_rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [
            x1+radius, y1,
            x1+radius, y1,
            x2-radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y1+radius,
            x2, y1+radius,
            x2, y2-radius,
            x2, y2-radius,
            x2, y2,
            x2-radius, y2,
            x2-radius, y2,
            x1+radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y2-radius,
            x1, y2-radius,
            x1, y1+radius,
            x1, y1+radius,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, e):
        if not self.disabled:
            self.itemconfig(self.rect, fill=self.hover_color)
            self.config(cursor="hand2")
    
    def on_leave(self, e):
        if not self.disabled:
            self.itemconfig(self.rect, fill=self.bg_color)
            self.config(cursor="")
    
    def on_click(self, e):
        if not self.disabled and self.command:
            self.command()
    
    def set_state(self, state):
        self.disabled = (state == "disabled")
        if self.disabled:
            self.itemconfig(self.rect, fill="#B0B0B0")
            self.itemconfig(self.text_id, fill="#E0E0E0")
            self.config(cursor="")
        else:
            self.itemconfig(self.rect, fill=self.bg_color)
            self.itemconfig(self.text_id, fill=self.text_color)


class DARTAnalyzerProGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DART 재무제표 분석 시스템 Pro")
        self.root.geometry("1100x800")
        self.root.resizable(True, True)
        
        # 색상 팔레트
        self.colors = {
            'bg': '#F8F9FA',
            'card': '#FFFFFF',
            'primary': '#0A84FF',
            'primary_hover': '#0669CC',
            'success': '#34C759',
            'danger': '#FF3B30',
            'warning': '#FF9500',
            'text': '#1C1C1E',
            'text_secondary': '#8E8E93',
            'border': '#E5E5EA',
            'shadow': '#00000010'
        }
        
        self.analyzer = None
        self.search_results = []
        self.cancel_event = None
        self.options = {
            'report_code': '11011',
            'fs_div': 'CFS',
            'include_footnotes': True
        }
        
        self._setup_styles()
        self._create_layout()
    
    def _setup_styles(self):
        """스타일 설정"""
        self.root.configure(bg=self.colors['bg'])
        
        style = ttk.Style()
        style.theme_use('clam')
        
        # 공통 폰트
        self.fonts = {
            'title': ('Segoe UI', 24, 'bold'),
            'heading': ('Segoe UI', 14, 'bold'),
            'body': ('Segoe UI', 10),
            'small': ('Segoe UI', 9),
            'mono': ('Consolas', 9)
        }
        
        # 카드 스타일
        style.configure('Card.TFrame', background=self.colors['card'], relief='flat')
        style.configure('TLabel', background=self.colors['card'], 
                       foreground=self.colors['text'], font=self.fonts['body'])
        style.configure('Title.TLabel', font=self.fonts['title'], 
                       foreground=self.colors['text'])
        style.configure('Heading.TLabel', font=self.fonts['heading'])
        style.configure('Secondary.TLabel', foreground=self.colors['text_secondary'])
        
        # 입력 필드
        style.configure('Modern.TEntry', fieldbackground=self.colors['card'],
                       borderwidth=1, relief='solid')
        
        # 진행바
        style.configure('Modern.Horizontal.TProgressbar',
                       troughcolor='#E5E5EA',
                       background=self.colors['primary'],
                       borderwidth=0,
                       thickness=8)
    
    def _create_layout(self):
        """레이아웃 생성"""
        # 메인 컨테이너
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)
        
        # 헤더
        self._create_header(main_container)
        
        # 스크롤 가능한 컨텐츠 영역
        canvas_frame = tk.Frame(main_container, bg=self.colors['bg'])
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=(20, 0))
        
        canvas = tk.Canvas(canvas_frame, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.colors['bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 컨텐츠 섹션들
        self._create_search_section(scrollable_frame)
        self._create_year_section(scrollable_frame)
        self._create_options_section(scrollable_frame)
        self._create_action_section(scrollable_frame)
        self._create_progress_section(scrollable_frame)
        
        # 마우스 휠 스크롤
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    def _create_header(self, parent):
        """헤더 생성"""
        header = self._create_card(parent)
        header.pack(fill=tk.X, pady=(0, 16))
        
        content = tk.Frame(header, bg=self.colors['card'])
        content.pack(fill=tk.X, padx=24, pady=20)
        
        # 좌측: 타이틀
        left_frame = tk.Frame(content, bg=self.colors['card'])
        left_frame.pack(side=tk.LEFT)
        
        icon_label = tk.Label(left_frame, text="📊", font=('Segoe UI', 28),
                             bg=self.colors['card'])
        icon_label.pack(side=tk.LEFT, padx=(0, 12))
        
        title_frame = tk.Frame(left_frame, bg=self.colors['card'])
        title_frame.pack(side=tk.LEFT)
        
        title = tk.Label(title_frame, text="DART 재무제표 분석",
                        font=self.fonts['title'], fg=self.colors['text'],
                        bg=self.colors['card'])
        title.pack(anchor=tk.W)
        
        subtitle = tk.Label(title_frame, text="금융감독원 전자공시시스템 데이터 분석 도구",
                           font=self.fonts['small'], fg=self.colors['text_secondary'],
                           bg=self.colors['card'])
        subtitle.pack(anchor=tk.W)
        
        # 우측: 버튼들
        right_frame = tk.Frame(content, bg=self.colors['card'])
        right_frame.pack(side=tk.RIGHT)
        
        settings_btn = ModernButton(right_frame, "⚙️ 설정", 
                                   self.open_settings_dialog,
                                   width=100, height=36,
                                   bg_color="#5856D6", hover_color="#4745B8")
        settings_btn.pack(side=tk.LEFT, padx=(0, 8))
        
        self.cancel_btn_widget = ModernButton(right_frame, "⏹ 취소",
                                             self.request_cancel,
                                             width=100, height=36,
                                             bg_color=self.colors['danger'],
                                             hover_color="#CC2F26")
        self.cancel_btn_widget.pack(side=tk.LEFT)
        self.cancel_btn_widget.set_state("disabled")
    
    def _create_search_section(self, parent):
        """기업 검색 섹션"""
        card = self._create_card(parent)
        card.pack(fill=tk.X, pady=(0, 16))
        
        content = tk.Frame(card, bg=self.colors['card'])
        content.pack(fill=tk.X, padx=24, pady=20)
        
        # 섹션 헤더
        header = tk.Label(content, text="1. 기업 검색", 
                         font=self.fonts['heading'], fg=self.colors['text'],
                         bg=self.colors['card'])
        header.pack(anchor=tk.W, pady=(0, 12))
        
        # 검색 입력
        search_frame = tk.Frame(content, bg=self.colors['card'])
        search_frame.pack(fill=tk.X, pady=(0, 16))
        
        search_input_frame = tk.Frame(search_frame, bg='white', 
                                     highlightbackground=self.colors['border'],
                                     highlightthickness=1)
        search_input_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        search_icon = tk.Label(search_input_frame, text="🔍", font=('Segoe UI', 12),
                              bg='white')
        search_icon.pack(side=tk.LEFT, padx=(12, 8))
        
        self.company_entry = tk.Entry(search_input_frame, font=self.fonts['body'],
                                     bg='white', fg=self.colors['text'],
                                     relief=tk.FLAT, borderwidth=0)
        self.company_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=10)
        self.company_entry.insert(0, "기업명을 입력하세요")
        self.company_entry.bind('<FocusIn>', lambda e: self.company_entry.delete(0, tk.END) 
                               if self.company_entry.get() == "기업명을 입력하세요" else None)
        self.company_entry.bind('<Return>', lambda e: self.search_company())
        
        self.search_btn_widget = ModernButton(search_frame, "검색", 
                                             self.search_company,
                                             width=100, height=42)
        self.search_btn_widget.pack(side=tk.LEFT, padx=(12, 0))
        
        # 검색 결과
        result_label = tk.Label(content, text="검색 결과", 
                               font=self.fonts['body'], fg=self.colors['text_secondary'],
                               bg=self.colors['card'])
        result_label.pack(anchor=tk.W, pady=(0, 8))
        
        result_frame = tk.Frame(content, bg='white',
                               highlightbackground=self.colors['border'],
                               highlightthickness=1)
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        self.result_listbox = tk.Listbox(result_frame, font=self.fonts['body'],
                                        bg='white', fg=self.colors['text'],
                                        selectbackground=self.colors['primary'],
                                        selectforeground='white',
                                        relief=tk.FLAT, borderwidth=0,
                                        height=6, activestyle='none')
        self.result_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL,
                                 command=self.result_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.result_listbox.config(yscrollcommand=scrollbar.set)
    
    def _create_year_section(self, parent):
        """연도 선택 섹션"""
        card = self._create_card(parent)
        card.pack(fill=tk.X, pady=(0, 16))
        
        content = tk.Frame(card, bg=self.colors['card'])
        content.pack(fill=tk.X, padx=24, pady=20)
        
        # 헤더
        header_frame = tk.Frame(content, bg=self.colors['card'])
        header_frame.pack(fill=tk.X, pady=(0, 12))
        
        header = tk.Label(header_frame, text="2. 분석 연도 선택",
                         font=self.fonts['heading'], fg=self.colors['text'],
                         bg=self.colors['card'])
        header.pack(side=tk.LEFT)
        
        tip = tk.Label(header_frame, text="최대 5개 연도 선택 가능",
                      font=self.fonts['small'], fg=self.colors['text_secondary'],
                      bg=self.colors['card'])
        tip.pack(side=tk.RIGHT)
        
        # 연도 체크박스
        current_year = datetime.now().year
        available_years = list(range(current_year - 1, current_year - 11, -1))
        
        self.year_vars = {}
        years_grid = tk.Frame(content, bg=self.colors['card'])
        years_grid.pack(fill=tk.X)
        
        for i, year in enumerate(available_years):
            var = tk.BooleanVar()
            self.year_vars[year] = var
            
            year_frame = tk.Frame(years_grid, bg='white',
                                 highlightbackground=self.colors['border'],
                                 highlightthickness=1)
            year_frame.grid(row=i//5, column=i%5, padx=6, pady=6, sticky='ew')
            
            cb = tk.Checkbutton(year_frame, text=f"{year}년", variable=var,
                               font=self.fonts['body'], bg='white',
                               fg=self.colors['text'],
                               activebackground='white',
                               selectcolor='white',
                               command=self.limit_year_selection,
                               relief=tk.FLAT, borderwidth=0,
                               padx=12, pady=8)
            cb.pack(fill=tk.BOTH)
        
        for i in range(5):
            years_grid.columnconfigure(i, weight=1, uniform='year')
        
        # 기본 선택 (최근 3년)
        for year in available_years[:3]:
            self.year_vars[year].set(True)
    
    def _create_options_section(self, parent):
        """출력 옵션 섹션"""
        card = self._create_card(parent)
        card.pack(fill=tk.X, pady=(0, 16))
        
        content = tk.Frame(card, bg=self.colors['card'])
        content.pack(fill=tk.X, padx=24, pady=20)
        
        # 헤더
        header = tk.Label(content, text="3. 출력 설정",
                         font=self.fonts['heading'], fg=self.colors['text'],
                         bg=self.colors['card'])
        header.pack(anchor=tk.W, pady=(0, 12))
        
        # 파일명 입력
        file_frame = tk.Frame(content, bg=self.colors['card'])
        file_frame.pack(fill=tk.X)
        
        file_label = tk.Label(file_frame, text="파일명",
                             font=self.fonts['body'], fg=self.colors['text'],
                             bg=self.colors['card'], width=10, anchor=tk.W)
        file_label.pack(side=tk.LEFT, padx=(0, 12))
        
        file_input_frame = tk.Frame(file_frame, bg='white',
                                   highlightbackground=self.colors['border'],
                                   highlightthickness=1)
        file_input_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.filename_var = tk.StringVar(value="자동 생성")
        self.filename_entry = tk.Entry(file_input_frame, 
                                      textvariable=self.filename_var,
                                      font=self.fonts['body'],
                                      bg='white', fg=self.colors['text'],
                                      relief=tk.FLAT, borderwidth=0)
        self.filename_entry.pack(fill=tk.BOTH, padx=12, pady=10)
        
        browse_btn = ModernButton(file_frame, "📁 찾아보기",
                                 self.select_save_location,
                                 width=120, height=42,
                                 bg_color="#5856D6", hover_color="#4745B8")
        browse_btn.pack(side=tk.LEFT, padx=(12, 0))
    
    def _create_action_section(self, parent):
        """실행 버튼 섹션"""
        action_frame = tk.Frame(parent, bg=self.colors['bg'])
        action_frame.pack(fill=tk.X, pady=20)
        
        self.analyze_btn_widget = ModernButton(action_frame, "🚀 분석 시작",
                                              self.start_analysis,
                                              width=200, height=50,
                                              bg_color=self.colors['success'],
                                              hover_color="#28A745")
        self.analyze_btn_widget.pack()
    
    def _create_progress_section(self, parent):
        """진행상황 섹션"""
        card = self._create_card(parent)
        card.pack(fill=tk.BOTH, expand=True)
        
        content = tk.Frame(card, bg=self.colors['card'])
        content.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)
        
        # 헤더
        header_frame = tk.Frame(content, bg=self.colors['card'])
        header_frame.pack(fill=tk.X, pady=(0, 12))
        
        header = tk.Label(header_frame, text="진행상황",
                         font=self.fonts['heading'], fg=self.colors['text'],
                         bg=self.colors['card'])
        header.pack(side=tk.LEFT)
        
        self.progress_label = tk.Label(header_frame, text="0%",
                                      font=self.fonts['body'],
                                      fg=self.colors['text_secondary'],
                                      bg=self.colors['card'])
        self.progress_label.pack(side=tk.RIGHT)
        
        # 진행바
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(content, variable=self.progress_var,
                                           maximum=100, mode='determinate',
                                           style='Modern.Horizontal.TProgressbar')
        self.progress_bar.pack(fill=tk.X, pady=(0, 16))
        
        # 로그 영역
        log_frame = tk.Frame(content, bg='#1E1E1E',
                           highlightbackground=self.colors['border'],
                           highlightthickness=1)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(log_frame, font=self.fonts['mono'],
                               bg='#1E1E1E', fg='#D4D4D4',
                               relief=tk.FLAT, borderwidth=0,
                               wrap=tk.WORD, height=12)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=12)
        
        log_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL,
                                  command=self.log_text.yview)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=log_scroll.set, state=tk.DISABLED)
    
    def _create_card(self, parent):
        """카드 위젯 생성"""
        card = tk.Frame(parent, bg=self.colors['card'],
                       highlightbackground=self.colors['border'],
                       highlightthickness=1)
        return card
    
    def open_settings_dialog(self):
        """설정 다이얼로그"""
        dlg = tk.Toplevel(self.root)
        dlg.title("설정")
        dlg.geometry("520x420")
        dlg.resizable(False, False)
        dlg.configure(bg=self.colors['bg'])
        
        # 센터 정렬
        dlg.transient(self.root)
        dlg.grab_set()
        
        main = tk.Frame(dlg, bg=self.colors['bg'])
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # API 키 섹션
        api_card = self._create_card(main)
        api_card.pack(fill=tk.X, pady=(0, 12))
        
        api_content = tk.Frame(api_card, bg=self.colors['card'])
        api_content.pack(fill=tk.X, padx=20, pady=16)
        
        tk.Label(api_content, text="API 키", font=self.fonts['heading'],
                bg=self.colors['card'], fg=self.colors['text']).pack(anchor=tk.W, pady=(0, 8))
        
        api_var = tk.StringVar()
        try:
            api_var.set(keyring.get_password('dart_api_key', 'henry') or '')
        except:
            api_var.set('')
        
        api_frame = tk.Frame(api_content, bg='white',
                           highlightbackground=self.colors['border'],
                           highlightthickness=1)
        api_frame.pack(fill=tk.X, pady=(0, 8))
        
        api_entry = tk.Entry(api_frame, textvariable=api_var, font=self.fonts['body'],
                           show='*', bg='white', fg=self.colors['text'],
                           relief=tk.FLAT, borderwidth=0)
        api_entry.pack(fill=tk.X, padx=12, pady=10)
        
        def save_api_key():
            key = api_var.get().strip()
            if not key:
                messagebox.showwarning("경고", "API 키를 입력하세요.")
                return
            try:
                keyring.set_password('dart_api_key', 'henry', key)
                if self.analyzer:
                    self.analyzer.api_key = key
                messagebox.showinfo("완료", "API 키가 저장되었습니다.")
            except Exception as e:
                messagebox.showerror("오류", f"API 키 저장 실패: {e}")
        
        def test_api_key():
            key = api_var.get().strip()
            if not key:
                messagebox.showwarning("경고", "API 키를 입력하세요.")
                return
            try:
                url = "https://opendart.fss.or.kr/api/corpCode.xml"
                resp = rq.get(url, params={'crtfc_key': key}, timeout=20)
                if resp.status_code == 200:
                    zipfile.ZipFile(BytesIO(resp.content))
                    messagebox.showinfo("성공", "✅ API 키가 유효합니다.")
                else:
                    messagebox.showerror("실패", f"응답 코드: {resp.status_code}")
            except Exception as e:
                messagebox.showerror("오류", f"검증 실패: {e}")
        
        btn_frame = tk.Frame(api_content, bg=self.colors['card'])
        btn_frame.pack(fill=tk.X)
        
        ModernButton(btn_frame, "저장", save_api_key, width=100, height=36,
                    bg_color=self.colors['success'], hover_color="#28A745").pack(side=tk.LEFT, padx=(0, 8))
        ModernButton(btn_frame, "테스트", test_api_key, width=100, height=36).pack(side=tk.LEFT)
        
        # 보고서 옵션 섹션
        report_card = self._create_card(main)
        report_card.pack(fill=tk.X)
        
        report_content = tk.Frame(report_card, bg=self.colors['card'])
        report_content.pack(fill=tk.X, padx=20, pady=16)
        
        tk.Label(report_content, text="보고서 설정", font=self.fonts['heading'],
                bg=self.colors['card'], fg=self.colors['text']).pack(anchor=tk.W, pady=(0, 12))
        
        # 보고서 유형
        report_frame = tk.Frame(report_content, bg=self.colors['card'])
        report_frame.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(report_frame, text="보고서 유형", font=self.fonts['body'],
                bg=self.colors['card'], width=12, anchor=tk.W).pack(side=tk.LEFT)
        
        report_map = {
            '사업보고서': '11011',
            '반기보고서': '11012',
            '1분기보고서': '11013',
            '3분기보고서': '11014'
        }
        report_var = tk.StringVar(value=[k for k, v in report_map.items() 
                                        if v == self.options['report_code']][0])
        report_cb = ttk.Combobox(report_frame, textvariable=report_var,
                                values=list(report_map.keys()),
                                state='readonly', font=self.fonts['body'])
        report_cb.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 연결/개별
        fs_frame = tk.Frame(report_content, bg=self.colors['card'])
        fs_frame.pack(fill=tk.X, pady=(0, 8))
        
        tk.Label(fs_frame, text="재무제표", font=self.fonts['body'],
                bg=self.colors['card'], width=12, anchor=tk.W).pack(side=tk.LEFT)
        
        fs_map = {'연결재무제표': 'CFS', '개별재무제표': 'OFS'}
        fs_var = tk.StringVar(value=[k for k, v in fs_map.items()
                                    if v == self.options['fs_div']][0])
        fs_cb = ttk.Combobox(fs_frame, textvariable=fs_var,
                            values=list(fs_map.keys()),
                            state='readonly', font=self.fonts['body'])
        fs_cb.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 주석 포함
        include_var = tk.BooleanVar(value=self.options['include_footnotes'])
        tk.Checkbutton(report_content, text="주석 상세 포함",
                      variable=include_var, font=self.fonts['body'],
                      bg=self.colors['card'], fg=self.colors['text'],
                      selectcolor='white', activebackground=self.colors['card'],
                      relief=tk.FLAT).pack(anchor=tk.W, pady=(8, 0))
        
        # 하단 버튼
        bottom_frame = tk.Frame(main, bg=self.colors['bg'])
        bottom_frame.pack(fill=tk.X, pady=(12, 0))
        
        def apply_settings():
            self.options['report_code'] = report_map.get(report_var.get(), '11011')
            self.options['fs_div'] = fs_map.get(fs_var.get(), 'CFS')
            self.options['include_footnotes'] = include_var.get()
            dlg.destroy()
        
        ModernButton(bottom_frame, "✓ 적용", apply_settings, width=240, height=44,
                    bg_color=self.colors['primary']).pack(side=tk.RIGHT)
        ModernButton(bottom_frame, "취소", dlg.destroy, width=100, height=44,
                    bg_color="#8E8E93", hover_color="#6E6E73").pack(side=tk.RIGHT, padx=(0, 8))
    
    def request_cancel(self):
        """분석 취소"""
        if self.cancel_event and not self.cancel_event.is_set():
            self.cancel_event.set()
            self.log("⏹️ 취소 요청됨. 현재 단계 완료 후 중단됩니다.")
    
    def limit_year_selection(self):
        """최대 5개 연도 선택 제한"""
        selected = [year for year, var in self.year_vars.items() if var.get()]
        if len(selected) > 5:
            messagebox.showwarning("선택 제한", "최대 5개 연도만 선택할 수 있습니다.")
            for year, var in self.year_vars.items():
                if var.get() and year not in selected[:5]:
                    var.set(False)
    
    def search_company(self):
        """기업 검색"""
        company_name = self.company_entry.get().strip()
        
        if not company_name or company_name == "기업명을 입력하세요":
            messagebox.showwarning("입력 필요", "기업명을 입력하세요.")
            return
        
        self.log(f"🔍 '{company_name}' 검색 중...")
        self.search_btn_widget.set_state("disabled")
        
        def search_thread():
            try:
                if not self.analyzer:
                    self.analyzer = DARTFinancialAnalyzer()
                
                url = f"{self.analyzer.base_url}/corpCode.xml"
                params = {'crtfc_key': self.analyzer.api_key}
                
                response = rq.get(url, params=params, timeout=20)
                if response.status_code != 200:
                    self.log(f"❌ 검색 실패: HTTP {response.status_code}")
                    return
                
                from bs4 import BeautifulSoup
                zip_file = zipfile.ZipFile(BytesIO(response.content))
                xml_data = zip_file.read('CORPCODE.xml').decode('utf-8')
                
                soup = BeautifulSoup(xml_data, 'xml')
                companies = soup.find_all('list')
                
                results = []
                for company in companies:
                    corp_name = company.find('corp_name').text
                    stock_code = company.find('stock_code')
                    stock_code_text = stock_code.text if stock_code is not None else ''
                    
                    if company_name.lower() in corp_name.lower():
                        results.append({
                            'corp_name': corp_name,
                            'corp_code': company.find('corp_code').text,
                            'stock_code': stock_code_text
                        })
                
                self.search_results = results
                self.root.after(0, self.update_search_results)
                
            except Exception as e:
                self.log(f"❌ 검색 오류: {e}")
            finally:
                self.root.after(0, lambda: self.search_btn_widget.set_state("normal"))
        
        threading.Thread(target=search_thread, daemon=True).start()
    
    def update_search_results(self):
        """검색 결과 업데이트"""
        self.result_listbox.delete(0, tk.END)
        
        if not self.search_results:
            self.log("❌ 검색 결과가 없습니다.")
            self.result_listbox.insert(tk.END, "검색 결과가 없습니다.")
            return
        
        self.log(f"✅ {len(self.search_results)}개 기업 발견")
        
        # 상장사 우선 정렬
        listed = [r for r in self.search_results if r['stock_code']]
        unlisted = [r for r in self.search_results if not r['stock_code']]
        
        for result in listed + unlisted:
            display = f"  {result['corp_name']}"
            if result['stock_code']:
                display += f"  [{result['stock_code']}]"
            else:
                display += "  [비상장]"
            
            self.result_listbox.insert(tk.END, display)
    
    def select_save_location(self):
        """저장 위치 선택"""
        default_dir = os.path.join(os.path.expanduser('~'), 'Desktop')
        try:
            os.makedirs(default_dir, exist_ok=True)
        except:
            pass
        
        initial_name = self.filename_var.get()
        if initial_name == "자동 생성" or not initial_name:
            initial_name = "재무제표_분석.xlsx"
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel 파일", "*.xlsx"), ("모든 파일", "*.*")],
            initialfile=initial_name,
            initialdir=default_dir,
            title="저장 위치 선택"
        )
        
        if filename:
            self.filename_var.set(filename)
            self.log(f"💾 저장 경로: {filename}")
    
    def start_analysis(self):
        """분석 시작"""
        # 기업 선택 확인
        selected_idx = self.result_listbox.curselection()
        if not selected_idx:
            messagebox.showwarning("선택 필요", "분석할 기업을 선택하세요.")
            return
        
        selected_company = self.search_results[selected_idx[0]]
        
        # 연도 선택 확인
        selected_years = sorted([year for year, var in self.year_vars.items() if var.get()])
        if not selected_years:
            messagebox.showwarning("선택 필요", "최소 1개 연도를 선택하세요.")
            return
        
        # 확인 다이얼로그
        year_str = ", ".join(map(str, selected_years))
        confirm_msg = (
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"기업명: {selected_company['corp_name']}\n"
            f"분석 연도: {year_str}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"분석을 시작하시겠습니까?"
        )
        
        if not messagebox.askyesno("분석 시작 확인", confirm_msg):
            return
        
        # UI 상태 변경
        self.analyze_btn_widget.set_state("disabled")
        self.search_btn_widget.set_state("disabled")
        self.cancel_btn_widget.set_state("normal")
        self.cancel_event = threading.Event()
        
        # 진행상황 초기화
        self.progress_var.set(0)
        self.progress_label.config(text="0%")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        output_file = self.filename_var.get()
        if output_file == "자동 생성":
            output_file = None
        
        # 백그라운드 분석 시작
        def analysis_thread():
            try:
                if not self.analyzer:
                    self.analyzer = DARTFinancialAnalyzer()
                
                corp_code = selected_company['corp_code']
                company_name = selected_company['corp_name']
                
                self.log("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
                self.log(f"🚀 분석 시작: {company_name}")
                self.log(f"📅 분석 연도: {year_str}")
                self.log("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
                
                total_steps = len(selected_years) + 1
                current_step = 0
                
                all_year_data = {}
                all_footnotes = {}
                
                # 연도별 데이터 수집
                for year in selected_years:
                    if self.cancel_event.is_set():
                        self.log("\n⚠️ 사용자에 의해 취소되었습니다.")
                        return
                    
                    self.log(f"📊 {year}년 재무제표 수집 중...")
                    
                    df = self.analyzer.get_financial_statement(
                        corp_code, year,
                        report_code=self.options.get('report_code', '11011'),
                        fs_div=self.options.get('fs_div', 'CFS')
                    )
                    
                    if df is not None and not df.empty:
                        all_year_data[year] = df
                        self.log(f"   ✓ {len(df)}개 항목 수집 완료")
                        
                        # 주석 수집
                        if self.options.get('include_footnotes', True):
                            self.log(f"   📝 주석 수집 중...")
                            rcept_no = self.analyzer.get_rcept_no(corp_code, year)
                            if rcept_no:
                                footnotes = self.analyzer.get_footnote_details(rcept_no)
                                all_footnotes[year] = footnotes
                                self.log(f"   ✓ 주석 수집 완료")
                            else:
                                all_footnotes[year] = {}
                    else:
                        self.log(f"   ⚠️ {year}년 데이터 없음")
                    
                    current_step += 1
                    progress = (current_step / total_steps) * 100
                    
                    def update_ui(p=progress):
                        self.progress_var.set(p)
                        self.progress_label.config(text=f"{int(p)}%")
                    
                    self.root.after(0, update_ui)
                
                if not all_year_data:
                    self.log("\n❌ 조회된 재무제표가 없습니다.")
                    messagebox.showerror("데이터 없음", "조회된 재무제표가 없습니다.")
                    return
                
                # 엑셀 파일 생성
                self.log("\n📝 Excel 파일 생성 중...")
                
                out_path = output_file
                if out_path is None or not os.path.splitext(out_path)[1]:
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    import re
                    safe_name = re.sub(r'[\\/:*?"<>|]', '_', company_name)
                    filename = f"{safe_name}_{min(selected_years)}-{max(selected_years)}_{timestamp}.xlsx"
                    default_dir = os.path.join(os.path.expanduser('~'), 'Desktop')
                    out_path = os.path.join(default_dir, filename)
                
                out_path = os.path.abspath(out_path)
                out_dir = os.path.dirname(out_path)
                if out_dir:
                    os.makedirs(out_dir, exist_ok=True)
                
                self.analyzer._export_to_excel(all_year_data, all_footnotes, out_path, company_name)
                
                # 완료
                def finish():
                    self.progress_var.set(100)
                    self.progress_label.config(text="100%")
                
                self.root.after(0, finish)
                
                self.log("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
                self.log("✅ 분석 완료!")
                self.log(f"💾 파일: {out_path}")
                self.log("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
                
                # 완료 다이얼로그
                def show_complete():
                    result = messagebox.askyesno(
                        "분석 완료",
                        f"✅ 분석이 성공적으로 완료되었습니다!\n\n"
                        f"📁 파일 위치:\n{out_path}\n\n"
                        f"파일을 열어보시겠습니까?"
                    )
                    if result:
                        try:
                            os.startfile(out_path)
                        except Exception as e:
                            messagebox.showerror("오류", f"파일 열기 실패:\n{e}")
                
                self.root.after(0, show_complete)
                
            except Exception as e:
                self.log(f"\n❌ 오류 발생: {e}")
                import traceback
                self.log(traceback.format_exc())
                
                def show_error():
                    messagebox.showerror("오류", f"분석 중 오류가 발생했습니다:\n\n{e}")
                
                self.root.after(0, show_error)
                
            finally:
                def reset_ui():
                    self.analyze_btn_widget.set_state("normal")
                    self.search_btn_widget.set_state("normal")
                    self.cancel_btn_widget.set_state("disabled")
                
                self.root.after(0, reset_ui)
        
        threading.Thread(target=analysis_thread, daemon=True).start()
    
    def log(self, message):
        """로그 메시지 출력"""
        def update_log():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        
        if threading.current_thread() == threading.main_thread():
            update_log()
        else:
            self.root.after(0, update_log)


def main():
    root = tk.Tk()
    
    # 윈도우 아이콘 설정 (선택사항)
    try:
        root.iconbitmap(default='icon.ico')
    except:
        pass
    
    app = DARTAnalyzerProGUI(root)
    
    # 창 최소 크기 설정
    root.minsize(900, 700)
    
    # 센터 정렬
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()


if __name__ == "__main__":
    main()