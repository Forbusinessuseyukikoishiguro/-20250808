#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
フォルダ連番コピーツール

【機能】
- フォルダを選択して中身ごと完全コピー
- コピー先フォルダ名に連番を自動付与
- 複数回コピーで一括作成
- 進捗表示とプレビュー機能
- 安全性確保（上書き防止）

【必要なライブラリ】
標準ライブラリのみで動作

【活用場面】
- 開発環境のバックアップ作成
- テスト用フォルダの複製
- プロジェクト版管理
- 設定ファイルのバリエーション作成

作成者: [あなたの名前]
更新日: 2024-08-08
目的: ファイル管理の効率化
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import shutil
import os
from pathlib import Path
import threading
import time
from typing import List, Optional

class FolderCopyIncrementTool:
    """フォルダ連番コピーツール"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("フォルダ連番コピーツール")
        self.root.geometry("800x600")
        
        # 変数の初期化
        self.source_folder = tk.StringVar()
        self.destination_folder = tk.StringVar()
        self.copy_count = tk.IntVar(value=3)
        self.start_number = tk.IntVar(value=1)
        self.folder_suffix = tk.StringVar(value="copy")
        self.overwrite_mode = tk.StringVar(value="skip")
        
        # 進捗管理
        self.is_copying = False
        self.copy_thread = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """UIセットアップ"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # フォルダ選択エリア
        self.create_folder_selection_area(main_frame)
        
        # コピー設定エリア
        self.create_copy_settings_area(main_frame)
        
        # プレビューエリア
        self.create_preview_area(main_frame)
        
        # 進捗エリア
        self.create_progress_area(main_frame)
        
        # ボタンエリア
        self.create_button_area(main_frame)
        
        # ステータスエリア
        self.create_status_area(main_frame)
        
        # グリッド設定
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
    
    def create_folder_selection_area(self, parent):
        """フォルダ選択エリア作成"""
        folder_frame = ttk.LabelFrame(parent, text="フォルダ選択", padding="5")
        folder_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        folder_frame.columnconfigure(1, weight=1)
        
        # コピー元フォルダ
        ttk.Label(folder_frame, text="コピー元フォルダ:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        ttk.Entry(folder_frame, textvariable=self.source_folder, width=60).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(folder_frame, text="参照", command=self.browse_source_folder).grid(row=0, column=2)
        
        # コピー先フォルダ
        ttk.Label(folder_frame, text="コピー先親フォルダ:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(folder_frame, textvariable=self.destination_folder, width=60).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        ttk.Button(folder_frame, text="参照", command=self.browse_destination_folder).grid(row=1, column=2, pady=(5, 0))
    
    def create_copy_settings_area(self, parent):
        """コピー設定エリア作成"""
        settings_frame = ttk.LabelFrame(parent, text="コピー設定", padding="5")
        settings_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 第1行：コピー回数と開始番号
        ttk.Label(settings_frame, text="コピー回数:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        copy_count_spin = ttk.Spinbox(settings_frame, from_=1, to=100, textvariable=self.copy_count, width=10)
        copy_count_spin.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        copy_count_spin.bind('<KeyRelease>', self.update_preview)
        copy_count_spin.bind('<<Increment>>', self.update_preview)
        copy_count_spin.bind('<<Decrement>>', self.update_preview)
        
        ttk.Label(settings_frame, text="開始番号:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        start_number_spin = ttk.Spinbox(settings_frame, from_=0, to=1000, textvariable=self.start_number, width=10)
        start_number_spin.grid(row=0, column=3, sticky=tk.W, padx=(0, 20))
        start_number_spin.bind('<KeyRelease>', self.update_preview)
        start_number_spin.bind('<<Increment>>', self.update_preview)
        start_number_spin.bind('<<Decrement>>', self.update_preview)
        
        # 第2行：サフィックスと上書きモード
        ttk.Label(settings_frame, text="フォルダ名サフィックス:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        suffix_entry = ttk.Entry(settings_frame, textvariable=self.folder_suffix, width=15)
        suffix_entry.grid(row=1, column=1, sticky=tk.W, pady=(5, 0), padx=(0, 20))
        suffix_entry.bind('<KeyRelease>', self.update_preview)
        
        ttk.Label(settings_frame, text="既存フォルダ:").grid(row=1, column=2, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        overwrite_combo = ttk.Combobox(settings_frame, textvariable=self.overwrite_mode, width=15)
        overwrite_combo['values'] = ('skip', 'overwrite', 'rename')
        overwrite_combo.grid(row=1, column=3, sticky=tk.W, pady=(5, 0))
        overwrite_combo.bind('<<ComboboxSelected>>', self.update_preview)
        
        # 説明ラベル
        help_text = "例: フォルダ名が'project'の場合 → 'project_copy_1', 'project_copy_2', ..."
        ttk.Label(settings_frame, text=help_text, font=("", 8)).grid(row=2, column=0, columnspan=4, sticky=tk.W, pady=(10, 0))
    
    def create_preview_area(self, parent):
        """プレビューエリア作成"""
        preview_frame = ttk.LabelFrame(parent, text="コピー予定リスト", padding="5")
        preview_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(1, weight=1)
        
        # プレビュー更新ボタン
        ttk.Button(preview_frame, text="🔄 プレビュー更新", command=self.update_preview).grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        # プレビューテキスト
        self.preview_text = scrolledtext.ScrolledText(preview_frame, height=10, width=80)
        self.preview_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    def create_progress_area(self, parent):
        """進捗表示エリア作成"""
        progress_frame = ttk.LabelFrame(parent, text="進捗状況", padding="5")
        progress_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        progress_frame.columnconfigure(0, weight=1)
        
        # 進捗バー
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 進捗ラベル
        self.progress_label = ttk.Label(progress_frame, text="待機中...")
        self.progress_label.grid(row=1, column=0, sticky=tk.W)
    
    def create_button_area(self, parent):
        """ボタンエリア作成"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=4, column=0, columnspan=2, pady=(0, 10))
        
        # コピー実行ボタン
        self.copy_button = ttk.Button(button_frame, text="📁 コピー実行", command=self.start_copy, style="Accent.TButton")
        self.copy_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 停止ボタン
        self.stop_button = ttk.Button(button_frame, text="⏹️ 停止", command=self.stop_copy, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # その他のボタン
        ttk.Button(button_frame, text="📂 コピー先を開く", command=self.open_destination_folder).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="🧹 クリア", command=self.clear_all).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="📋 サンプル設定", command=self.load_sample).pack(side=tk.LEFT)
    
    def create_status_area(self, parent):
        """ステータスエリア作成"""
        self.status_var = tk.StringVar(value="フォルダを選択してください")
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E))
        status_frame.columnconfigure(0, weight=1)
        
        ttk.Label(status_frame, textvariable=self.status_var, relief=tk.SUNKEN).grid(row=0, column=0, sticky=(tk.W, tk.E))
    
    def browse_source_folder(self):
        """コピー元フォルダ選択"""
        folder_path = filedialog.askdirectory(title="コピー元フォルダを選択")
        if folder_path:
            self.source_folder.set(folder_path)
            # コピー先が未設定の場合、同じ親ディレクトリを設定
            if not self.destination_folder.get():
                parent_dir = str(Path(folder_path).parent)
                self.destination_folder.set(parent_dir)
            self.update_preview()
    
    def browse_destination_folder(self):
        """コピー先親フォルダ選択"""
        folder_path = filedialog.askdirectory(title="コピー先親フォルダを選択")
        if folder_path:
            self.destination_folder.set(folder_path)
            self.update_preview()
    
    def update_preview(self, event=None):
        """プレビュー更新"""
        self.preview_text.delete(1.0, tk.END)
        
        if not self.source_folder.get():
            self.preview_text.insert(tk.END, "コピー元フォルダを選択してください。")
            return
        
        if not self.destination_folder.get():
            self.preview_text.insert(tk.END, "コピー先親フォルダを選択してください。")
            return
        
        try:
            source_path = Path(self.source_folder.get())
            dest_parent = Path(self.destination_folder.get())
            
            if not source_path.exists():
                self.preview_text.insert(tk.END, "エラー: コピー元フォルダが存在しません。")
                return
            
            if not dest_parent.exists():
                self.preview_text.insert(tk.END, "エラー: コピー先親フォルダが存在しません。")
                return
            
            # コピー予定リストの生成
            copy_list = self.generate_copy_list()
            
            # プレビュー表示
            self.preview_text.insert(tk.END, f"📁 コピー元: {source_path}\n")
            self.preview_text.insert(tk.END, f"📂 コピー先親フォルダ: {dest_parent}\n\n")
            self.preview_text.insert(tk.END, f"🔢 作成予定フォルダ数: {len(copy_list)}\n")
            self.preview_text.insert(tk.END, "=" * 50 + "\n\n")
            
            for i, (source, dest, status) in enumerate(copy_list, 1):
                status_icon = "✅" if status == "ready" else "⚠️" if status == "exists" else "❌"
                status_text = "作成予定" if status == "ready" else "既存(スキップ)" if status == "exists" else "エラー"
                
                self.preview_text.insert(tk.END, f"{i:2d}. {status_icon} {dest.name}\n")
                self.preview_text.insert(tk.END, f"    📍 {dest}\n")
                self.preview_text.insert(tk.END, f"    📊 状態: {status_text}\n\n")
            
            # 統計情報
            ready_count = sum(1 for _, _, status in copy_list if status == "ready")
            exists_count = sum(1 for _, _, status in copy_list if status == "exists")
            
            self.preview_text.insert(tk.END, "=" * 50 + "\n")
            self.preview_text.insert(tk.END, f"📊 統計情報:\n")
            self.preview_text.insert(tk.END, f"   新規作成: {ready_count}個\n")
            self.preview_text.insert(tk.END, f"   既存スキップ: {exists_count}個\n")
            
        except Exception as e:
            self.preview_text.insert(tk.END, f"プレビュー生成エラー: {e}")
    
    def generate_copy_list(self) -> List[tuple]:
        """コピーリスト生成"""
        copy_list = []
        source_path = Path(self.source_folder.get())
        dest_parent = Path(self.destination_folder.get())
        base_name = source_path.name
        suffix = self.folder_suffix.get()
        
        for i in range(self.copy_count.get()):
            number = self.start_number.get() + i
            if suffix:
                new_folder_name = f"{base_name}_{suffix}_{number}"
            else:
                new_folder_name = f"{base_name}_{number}"
            
            dest_path = dest_parent / new_folder_name
            
            # 既存チェック
            if dest_path.exists():
                if self.overwrite_mode.get() == "skip":
                    status = "exists"
                elif self.overwrite_mode.get() == "overwrite":
                    status = "ready"
                else:  # rename
                    # リネーム処理（番号を追加）
                    counter = 1
                    while dest_path.exists():
                        new_name = f"{new_folder_name}_{counter}"
                        dest_path = dest_parent / new_name
                        counter += 1
                    status = "ready"
            else:
                status = "ready"
            
            copy_list.append((source_path, dest_path, status))
        
        return copy_list
    
    def start_copy(self):
        """コピー開始"""
        if not self.source_folder.get() or not self.destination_folder.get():
            messagebox.showwarning("警告", "コピー元とコピー先フォルダを選択してください。")
            return
        
        if self.is_copying:
            messagebox.showwarning("警告", "既にコピー処理が実行中です。")
            return
        
        # 確認ダイアログ
        copy_list = self.generate_copy_list()
        ready_count = sum(1 for _, _, status in copy_list if status == "ready")
        
        if ready_count == 0:
            messagebox.showinfo("情報", "コピーするフォルダがありません。")
            return
        
        result = messagebox.askyesno("確認", f"{ready_count}個のフォルダをコピーします。実行しますか？")
        if not result:
            return
        
        # コピー開始
        self.is_copying = True
        self.copy_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        # 別スレッドでコピー実行
        self.copy_thread = threading.Thread(target=self.copy_worker, daemon=True)
        self.copy_thread.start()
    
    def copy_worker(self):
        """コピー処理ワーカー"""
        try:
            copy_list = self.generate_copy_list()
            ready_list = [(src, dest) for src, dest, status in copy_list if status == "ready"]
            
            total_items = len(ready_list)
            
            for i, (source, dest) in enumerate(ready_list):
                if not self.is_copying:  # 停止チェック
                    break
                
                # 進捗更新
                progress = (i / total_items) * 100
                self.progress_var.set(progress)
                self.progress_label.config(text=f"コピー中: {dest.name} ({i+1}/{total_items})")
                self.status_var.set(f"コピー中: {i+1}/{total_items}")
                
                try:
                    # フォルダコピー実行
                    if dest.exists() and self.overwrite_mode.get() == "overwrite":
                        shutil.rmtree(dest)
                    
                    shutil.copytree(source, dest)
                    
                    # 少し待機（進捗を見えるように）
                    time.sleep(0.1)
                    
                except Exception as e:
                    # エラーログを追加（実際の実装ではログファイルに記録）
                    error_msg = f"エラー: {dest.name} のコピーに失敗 - {e}"
                    self.root.after(0, lambda msg=error_msg: messagebox.showerror("コピーエラー", msg))
            
            # 完了処理
            if self.is_copying:  # 正常完了
                self.progress_var.set(100)
                self.progress_label.config(text=f"完了: {len(ready_list)}個のフォルダをコピーしました")
                self.status_var.set("コピー完了")
                self.root.after(0, lambda: messagebox.showinfo("完了", f"{len(ready_list)}個のフォルダのコピーが完了しました！"))
            else:  # 停止された場合
                self.progress_label.config(text="停止されました")
                self.status_var.set("停止")
        
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("エラー", f"コピー処理中にエラーが発生しました: {e}"))
        
        finally:
            # UI状態を戻す
            self.is_copying = False
            self.copy_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def stop_copy(self):
        """コピー停止"""
        if self.is_copying:
            self.is_copying = False
            self.progress_label.config(text="停止中...")
            self.status_var.set("停止中...")
    
    def open_destination_folder(self):
        """コピー先フォルダを開く"""
        if self.destination_folder.get() and Path(self.destination_folder.get()).exists():
            os.startfile(self.destination_folder.get())  # Windows
            # macOS: os.system(f'open "{self.destination_folder.get()}"')
            # Linux: os.system(f'xdg-open "{self.destination_folder.get()}"')
        else:
            messagebox.showwarning("警告", "コピー先フォルダが設定されていないか、存在しません。")
    
    def clear_all(self):
        """全項目クリア"""
        self.source_folder.set("")
        self.destination_folder.set("")
        self.copy_count.set(3)
        self.start_number.set(1)
        self.folder_suffix.set("copy")
        self.preview_text.delete(1.0, tk.END)
        self.progress_var.set(0)
        self.progress_label.config(text="待機中...")
        self.status_var.set("クリアしました")
    
    def load_sample(self):
        """サンプル設定読み込み"""
        # サンプル用のフォルダを作成
        try:
            import tempfile
            temp_dir = Path(tempfile.gettempdir())
            sample_source = temp_dir / "sample_project"
            
            # サンプルフォルダが存在しない場合は作成
            if not sample_source.exists():
                sample_source.mkdir()
                # サンプルファイルを作成
                (sample_source / "readme.txt").write_text("これはサンプルファイルです。")
                (sample_source / "config.ini").write_text("[settings]\nversion=1.0")
                sub_dir = sample_source / "subfolder"
                sub_dir.mkdir()
                (sub_dir / "data.csv").write_text("name,age\nTaro,30\nHanako,25")
            
            self.source_folder.set(str(sample_source))
            self.destination_folder.set(str(temp_dir))
            self.copy_count.set(5)
            self.folder_suffix.set("backup")
            
            self.update_preview()
            self.status_var.set("サンプル設定を読み込みました")
            
            messagebox.showinfo("完了", f"サンプル設定を読み込みました。\n\nサンプルフォルダ: {sample_source}")
            
        except Exception as e:
            messagebox.showerror("エラー", f"サンプル作成エラー: {e}")

def main():
    """メイン関数"""
    root = tk.Tk()
    app = FolderCopyIncrementTool(root)
    
    # スタイル設定
    style = ttk.Style()
    try:
        style.configure("Accent.TButton", foreground="white", background="blue")
    except:
        pass
    
    # メニューバー
    menubar = tk.Menu(root)
    root.config(menu=menubar)
    
    # ファイルメニュー
    file_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="ファイル", menu=file_menu)
    file_menu.add_command(label="サンプル設定", command=app.load_sample)
    file_menu.add_separator()
    file_menu.add_command(label="終了", command=root.quit)
    
    # ヘルプメニュー
    help_menu = tk.Menu(menubar, tearoff=0)
    menubar.add_cascade(label="ヘルプ", menu=help_menu)
    help_menu.add_command(label="使い方", command=lambda: messagebox.showinfo("使い方", 
        "1. コピー元フォルダを選択\n2. コピー先親フォルダを選択\n3. コピー回数と設定を調整\n4. プレビューで確認\n5. コピー実行"))
    
    root.mainloop()

if __name__ == '__main__':
    main()
