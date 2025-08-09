### login.py — нэвтрэх UI-г тусгаарласан файл

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import sqlite3
from main_dashboard import show_main_dashboard  # Dashboard функцийг импортоор татна

DB_PATH = "BaritechDB.db"

root = tk.Tk()
root.withdraw()

def show_login_window():
    login_window = tk.Toplevel()
    login_window.title("Нэвтрэх")
    login_window.geometry("1000x500")
    login_window.resizable(False, False)

    left_frame = tk.Frame(login_window, bg="white")
    left_frame.place(relx=0, rely=0, relwidth=0.55, relheight=1)

    try:
        logo_img = Image.open("logo.png")
        logo_img = logo_img.resize((180, 80))
        logo_tk = ImageTk.PhotoImage(logo_img)
        logo_label = tk.Label(left_frame, image=logo_tk, bg="white")
        logo_label.image = logo_tk
        logo_label.pack(anchor="nw", padx=40, pady=(30, 10))
    except:
        pass

    tk.Label(left_frame, text="Ухаалга", fg="red", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40, pady=(30, 0))
    tk.Label(left_frame, text="авто", fg="black", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)
    tk.Label(left_frame, text="зогсоолын", fg="black", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)
    tk.Label(left_frame, text="систем", fg="red", bg="white", font=("Arial", 30, "bold")).pack(anchor="w", padx=40)

    right_frame = tk.Frame(login_window, bg="#f7f7f7")
    right_frame.place(relx=0.55, rely=0, relwidth=0.45, relheight=1)

    tk.Label(right_frame, text="НЭВТРЭХ ХЭСЭГ", font=("Arial", 16, "bold"), bg="#f7f7f7").pack(pady=(70, 10))
    tk.Label(right_frame, text="Хэрэглэгчийн нэр нууц үгээ оруулна уу", bg="#f7f7f7", font=("Arial", 10)).pack(pady=(0, 20))

    user_entry = tk.Entry(right_frame, font=("Arial", 12), width=30)
    user_entry.pack(pady=5, ipady=5)

    pass_entry = tk.Entry(right_frame, show="*", font=("Arial", 12), width=30)
    pass_entry.pack(pady=5, ipady=5)

    error_label = tk.Label(right_frame, text="", fg="red", bg="#f7f7f7", font=("Arial", 10))
    error_label.pack(pady=(5, 5))

    def check_login():
        username = user_entry.get()
        password = pass_entry.get()
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        result = c.fetchone()
        conn.close()
        if result:
            login_window.destroy()
            show_main_dashboard(root)
        else:
            error_label.config(text="❌ Хэрэглэгчийн нэр эсвэл нууц үг буруу")

    tk.Button(right_frame, text="Нэвтрэх", command=check_login, bg="red", fg="white", font=("Arial", 12, "bold"), width=25).pack(pady=30)

show_login_window()
root.mainloop()