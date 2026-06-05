import tkinter as tk
from tkinter import ttk, messagebox

import psycopg2
from PIL import Image, ImageTk

conn = psycopg2.connect(database="basa_mai", user="postgres", password="123459")

ALLOWED_VALUES = {
    "name": [],
    "surname": [],
    "email": [],
    "faculty": [],
    "group_id": [],
    "zachetka": []
}


class StudentSystem:
    def __init__(self, conn):
        self.conn = conn
        self.cur = conn.cursor()
        self.reset_transaction()

    def reset_transaction(self):
        try:
            self.conn.rollback()
        except:
            pass

    def create_tables(self):
        self.reset_transaction()
        try:
            self.cur.execute("DROP TABLE IF EXISTS Exam CASCADE")
            self.cur.execute("DROP TABLE IF EXISTS Semester_plan CASCADE")
            self.cur.execute("DROP TABLE IF EXISTS Student CASCADE")
            self.cur.execute("DROP TABLE IF EXISTS Predmet CASCADE")
            self.cur.execute("DROP TABLE IF EXISTS \"Group\" CASCADE")

            self.cur.execute("""
                CREATE TABLE \"Group\" (
                    group_id SERIAL PRIMARY KEY,
                    name VARCHAR(50),
                    kurs INTEGER,
                    specialization VARCHAR(100),
                    form_st VARCHAR(20)
                )
            """)

            self.cur.execute("""
                CREATE TABLE Student (
                    student_id SERIAL PRIMARY KEY,
                    name VARCHAR(50),
                    surname VARCHAR(50),
                    email VARCHAR(100),
                    telephone TEXT,
                    faculty VARCHAR(100),
                    enrollment_date DATE,
                    group_id INTEGER REFERENCES \"Group\"(group_id),
                    zachetka VARCHAR(20)
                )
            """)

            self.cur.execute("""
                CREATE TABLE Predmet (
                    predmet_id SERIAL PRIMARY KEY,
                    name VARCHAR(100),
                    date DATE,
                    teacher VARCHAR(100),
                    kabinet_number VARCHAR(20)
                )
            """)

            self.cur.execute("""
                CREATE TABLE Semester_plan (
                    semester_plan_id SERIAL PRIMARY KEY,
                    group_id INTEGER REFERENCES \"Group\"(group_id),
                    predmet_id INTEGER REFERENCES Predmet(predmet_id),
                    duration INTEGER
                )
            """)

            self.cur.execute("""
                CREATE TABLE Exam (
                    exam_id SERIAL PRIMARY KEY,
                    predmet_id INTEGER REFERENCES Predmet(predmet_id),
                    student_id INTEGER REFERENCES Student(student_id),
                    date DATE,
                    itog INTEGER,
                    type VARCHAR(20)
                )
            """)

            self.cur.execute("""
                INSERT INTO \"Group\" (name, kurs, specialization, form_st) VALUES
                ('м7о-301б-23', 3, 'Системный анализ и управление', 'Очная'),
                ('м3о-107-25', 1, 'Информатика и вычислительная техника', 'Очная'),
                ('м1о-666-94', 32, 'Вампиры', 'Заочная')
            """)

            self.conn.commit()
            messagebox.showinfo("Победа", "База данных перезапущена \nДобавлены стоковые группы")
            return True
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")
            return False

    def add_group(self, name, kurs, specialization, form_st):
        self.reset_transaction()
        try:
            self.cur.execute("""
                INSERT INTO \"Group\" (name, kurs, specialization, form_st)
                VALUES (%s, %s, %s, %s) RETURNING group_id
            """, (name, kurs, specialization, form_st))
            group_id = self.cur.fetchone()[0]
            self.conn.commit()
            messagebox.showinfo("Победа", f"Группа '{name}' добавлена, ее ID: {group_id}")
            return group_id
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")
            return None

    def get_all_groups(self):
        self.reset_transaction()
        try:
            self.cur.execute("SELECT * FROM \"Group\" ORDER BY group_id")
            return self.cur.fetchall()
        except Exception as e:
            return []

    def delete_group(self, group_id):
        self.reset_transaction()
        try:
            self.cur.execute("SELECT COUNT(*) FROM Student WHERE group_id = %s", (group_id,))
            count = self.cur.fetchone()[0]
            if count > 0:
                messagebox.showerror("Ноу", f"Нельзя удалить группу! В ней {count} студентов, дайте им поучиться")
                return False
            self.cur.execute("DELETE FROM \"Group\" WHERE group_id = %s", (group_id,))
            self.conn.commit()
            messagebox.showinfo("Победа", f"Ура. Все отчислены. \n <Кириллов А.А.>")
            return True
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")
            return False

    def update_group(self, group_id, name, kurs, specialization, form_st):
        self.reset_transaction()
        try:
            self.cur.execute("""
                UPDATE \"Group\" SET name=%s, kurs=%s, specialization=%s, form_st=%s
                WHERE group_id=%s
            """, (name, kurs, specialization, form_st, group_id))
            self.conn.commit()
            messagebox.showinfo("Победа", "Данные группы обновлены")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")

    def validate_date(self, date_str):
        if not date_str or date_str.strip() == "":
            return None
        try:
            parts = date_str.split('-')
            if len(parts) != 3:
                messagebox.showerror("Ноу", "Дату нужно писать Год-Месяц-День")
                return None
            return date_str
        except:
            messagebox.showerror("Ноу", "Не правильно, попробуй еще раз")
            return None

    def check_allowed_value(self, field, value):
        if not value or value.strip() == "":
            return True
        if ALLOWED_VALUES.get(field) and len(ALLOWED_VALUES[field]) > 0:
            if value not in ALLOWED_VALUES[field]:
                field_names = {"name": "Имени", "surname": "Фамилии", "email": "Email",
                               "faculty": "Факультета", "group_id": "Группы", "zachetka": "Зачетки"}
                messagebox.showerror("Ошибка",
                                     f"Такой {field_names.get(field, field)} нет в списках, обратитесь к администратору")
                return False
        return True

    def add_student(self, name, surname, email, telephone, faculty, enrollment_date, group_id, zachetka):
        self.reset_transaction()
        try:
            if not self.check_allowed_value("name", name): return None
            if not self.check_allowed_value("surname", surname): return None
            if not self.check_allowed_value("email", email): return None
            if not self.check_allowed_value("faculty", faculty): return None

            if enrollment_date and enrollment_date.strip():
                enrollment_date = self.validate_date(enrollment_date)
                if enrollment_date is None: return None
            else:
                enrollment_date = None

            if group_id and str(group_id).strip():
                group_id = int(group_id)
            else:
                group_id = None

            self.cur.execute("""
                INSERT INTO Student (name, surname, email, telephone, faculty, enrollment_date, group_id, zachetka)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING student_id
            """, (name, surname, email, telephone, faculty, enrollment_date, group_id, zachetka))
            student_id = self.cur.fetchone()[0]
            self.conn.commit()
            messagebox.showinfo("Победа", f"Студент зачислен! ID: {student_id}")
            return student_id
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")
            return None

    def add_phone(self, student_id, phone):
        self.reset_transaction()
        try:
            self.cur.execute("SELECT telephone FROM Student WHERE student_id = %s", (student_id,))
            result = self.cur.fetchone()
            if not result:
                messagebox.showerror("Ноу", f"Студент не найден, возможно он отчислен")
                return
            current = result[0]
            new_phones = current + "," + phone if current else phone
            self.cur.execute("UPDATE Student SET telephone = %s WHERE student_id = %s", (new_phones, student_id))
            self.conn.commit()
            messagebox.showinfo("Победа", f"Телефон {phone} добавлен!")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")

    def update_student(self, student_id, **kwargs):
        self.reset_transaction()
        try:
            updates = []
            values = []
            for key, value in kwargs.items():
                if value and str(value).strip():
                    updates.append(f"{key} = %s")
                    values.append(value)
            if not updates:
                messagebox.showwarning("Warning", "Нет данных для обновления!")
                return
            values.append(student_id)
            query = f"UPDATE Student SET {', '.join(updates)} WHERE student_id = %s"
            self.cur.execute(query, values)
            self.conn.commit()
            messagebox.showinfo("победа", "Данные обновлены!")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")

    def delete_phone(self, student_id, phone_index):
        self.reset_transaction()
        try:
            self.cur.execute("SELECT telephone FROM Student WHERE student_id = %s", (student_id,))
            result = self.cur.fetchone()
            if not result:
                messagebox.showerror("Ноу", f"Студент не найден(")
                return
            phones_str = result[0]
            if phones_str:
                phones_list = phones_str.split(',')
                if 0 <= phone_index < len(phones_list):
                    deleted = phones_list.pop(phone_index)
                    new_phones = ','.join(phones_list)
                    self.cur.execute("UPDATE Student SET telephone = %s WHERE student_id = %s",
                                     (new_phones, student_id))
                    self.conn.commit()
                    messagebox.showinfo("Победа", f"Телефон {deleted} удален")
                else:
                    messagebox.showwarning("Warning", f"Неверный индекс! Доступны: 0-{len(phones_list) - 1}")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")

    def delete_student(self, student_id):
        self.reset_transaction()
        try:
            self.cur.execute("DELETE FROM Exam WHERE student_id = %s", (student_id,))
            self.cur.execute("DELETE FROM Student WHERE student_id = %s", (student_id,))
            self.conn.commit()
            messagebox.showinfo("Победа", f"Студент отчислен")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ноу", f"{e}")

    def find_student(self, search_by, search_value):
        self.reset_transaction()
        try:
            if search_by == "Имя":
                self.cur.execute("SELECT * FROM Student WHERE name ILIKE %s", (f"%{search_value}%",))
            elif search_by == "Фамилия":
                self.cur.execute("SELECT * FROM Student WHERE surname ILIKE %s", (f"%{search_value}%",))
            elif search_by == "Email":
                self.cur.execute("SELECT * FROM Student WHERE email ILIKE %s", (f"%{search_value}%",))
            elif search_by == "Телефон":
                self.cur.execute("SELECT * FROM Student WHERE telephone ILIKE %s", (f"%{search_value}%",))
            return self.cur.fetchall()
        except Exception as e:
            return []

    def get_all_students(self):
        self.reset_transaction()
        try:
            self.cur.execute("SELECT * FROM Student ORDER BY student_id")
            return self.cur.fetchall()
        except Exception as e:
            return []

    def close(self):
        try:
            self.cur.close()
            self.conn.close()
        except:
            pass


class AdminPanel:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Реверс бан лист")
        self.window.geometry("300x300")

        tk.Label(self.window, text="Разрешенные выражения", font=('Verdana', 14, 'bold')).pack(pady=10)

        self.entries = {}
        fields = [("Имя", "name"), ("Фамилия", "surname"), ("Email", "email"),
                  ("Факультет", "faculty"), ("ID группы", "group_id"), ("Зачетка", "zachetka")]

        for label, key in fields:
            frame = tk.Frame(self.window)
            frame.pack(fill='x', padx=20, pady=5)
            tk.Label(frame, text=label, width=15, anchor='w').pack(side='left')
            entry = tk.Entry(frame, width=30)
            entry.pack(side='left')
            self.entries[key] = entry

        def save():
            for key, entry in self.entries.items():
                val = entry.get().strip()
                ALLOWED_VALUES[key] = [v.strip() for v in val.split(',')] if val else []
            messagebox.showinfo("Победа", "Настройки сохранены)")
            self.window.destroy()

        tk.Button(self.window, text="Добавить", command=save, bg='green', fg='white').pack(pady=20)


class GroupManagement:
    def __init__(self, parent, system):
        self.system = system
        self.win = tk.Toplevel(parent)
        self.win.title("Группы")
        self.win.geometry("600x600")

        tk.Label(self.win, text="Группы", font=('Arial', 14, 'bold')).pack(pady=10)

        f = tk.Frame(self.win)
        f.pack(pady=10)

        tk.Label(f, text="Название:").grid(row=0, column=0, pady=5)
        self.name_e = tk.Entry(f, width=25)
        self.name_e.grid(row=0, column=1, pady=5)

        tk.Label(f, text="Курс:").grid(row=1, column=0, pady=5)
        self.kurs_e = tk.Entry(f, width=25)
        self.kurs_e.grid(row=1, column=1, pady=5)

        tk.Label(f, text="Специализация:").grid(row=2, column=0, pady=5)
        self.spec_e = tk.Entry(f, width=25)
        self.spec_e.grid(row=2, column=1, pady=5)

        tk.Label(f, text="Форма обучения:").grid(row=3, column=0, pady=5)
        self.form_cb = ttk.Combobox(f, values=["Очная", "Заочная", "Очно-заочная"], width=22)
        self.form_cb.set("Очная")
        self.form_cb.grid(row=3, column=1, pady=5)

        tk.Button(f, text="Добавить группу", command=self.add_grp, bg='green', fg='white', width=20).grid(row=4,
                                                                                                         column=0,
                                                                                                         columnspan=2,
                                                                                                         pady=10)

        columns = ("ID", "Название", "Курс", "Специализация", "Форма")
        self.tree = ttk.Treeview(self.win, columns=columns, show='headings', height=8)
        for c in columns:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=100)
        self.tree.pack(fill='both', expand=True, padx=10, pady=10)

        bf = tk.Frame(self.win)
        bf.pack(pady=10)
        tk.Button(bf, text="Обновить", command=self.refresh, bg='green', fg='white').pack(side='left', padx=5)
        tk.Button(bf, text="Удалить", command=self.del_grp, bg='red', fg='white').pack(side='left', padx=5)

        self.refresh()

    def add_grp(self):
        name = self.name_e.get()
        kurs = self.kurs_e.get()
        if name and kurs:
            try:
                self.system.add_group(name, int(kurs), self.spec_e.get(), self.form_cb.get())
                self.name_e.delete(0, tk.END)
                self.kurs_e.delete(0, tk.END)
                self.spec_e.delete(0, tk.END)
                self.refresh()
            except:
                messagebox.showerror("Ноу", "Курс это число")

    def refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for g in self.system.get_all_groups():
            self.tree.insert('', 'end', values=g)

    def del_grp(self):
        sel = self.tree.selection()
        if sel:
            gid = self.tree.item(sel[0])['values'][0]
            name = self.tree.item(sel[0])['values'][1]
            if messagebox.askyesno("Точно?", f"Стереть с лица земли группу '{name}'?"):
                if self.system.delete_group(gid):
                    self.refresh()


class StudentApp:
    def __init__(self, root, system):
        self.system = system
        self.root = root
        root.iconbitmap('convertio.in_i (1).ico')
        self.root.title("Маи база студентов")
        self.root.geometry("950x750")


        try:
            image = Image.open("Без названия.png")
            image = image.resize((650, 50), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(image)

            # Картинка в Label (не в Frame)
            top = tk.Label(root, image=self.photo)
            top.pack(fill='x', pady=5)

        except Exception as e:
            print(f"Ошибка загрузки картинки: {e}")
            # Если картинки нет - обычная панель
            top = tk.Frame(root, bg='lightgray', height=60)
            top.pack(fill='x', pady=5)
            tk.Button(top, text="🔄 Обновить", command=self.recreate_db,
                      bg='green', fg='white', font=('Arial', 10, 'bold')
                      ).pack(side='left', padx=10, pady=10)

        tk.Button(top, text="⌛ обновить", command=self.recreate_db, bg='green', fg='white',
                  font=('Arial', 10, 'bold')).pack(side='left', padx=10, pady=10)
        tk.Button(top, text="♛ админ панель", command=self.open_admin, bg='orange', fg='white',
                  font=('Arial', 10, 'bold')).pack(side='left', padx=10, pady=10)
        tk.Button(top, text="♟ группы", command=self.open_groups, bg='brown', fg='white',
                  font=('Arial', 10, 'bold')).pack(side='left', padx=10, pady=10)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        self.setup_add_tab()
        self.setup_phone_tab()
        self.setup_search_tab()
        self.setup_list_tab()

    def recreate_db(self):
        if messagebox.askyesno("Warning", "Обновить? Все старые студенты будут стерты"):
            if self.system.create_tables():
                self.load_groups()
                self.refresh_list()

    def open_admin(self):
        AdminPanel(self.root)

    def open_groups(self):
        GroupManagement(self.root, self.system)
        self.load_groups()

    def load_groups(self):
        groups = self.system.get_all_groups()
        self.group_cb['values'] = [f"{g[0]} - {g[1]}" for g in groups]

    def setup_add_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="✚ Добавить студента")

        fields = [("Имя:", "name"), ("Фамилия:", "surname"), ("Email:", "email"),
                  ("Телефон:", "phone"), ("Факультет:", "faculty"),
                  ("Дата (ГГГГ-ММ-ДД):", "date"), ("Зачетка:", "zachetka")]

        self.entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(frame, text=label, font=('Arial', 10)).grid(row=i, column=0, pady=8, padx=10, sticky='e')
            e = tk.Entry(frame, width=40, font=('Arial', 10))
            e.grid(row=i, column=1, pady=8, padx=10)
            self.entries[key] = e

        tk.Label(frame, text="Группа:", font=('Arial', 10)).grid(row=len(fields), column=0, pady=8, padx=10, sticky='e')
        self.group_cb = ttk.Combobox(frame, width=37, font=('Arial', 10))
        self.group_cb.grid(row=len(fields), column=1, pady=8, padx=10)

        tk.Button(frame, text="Добавить студента", command=self.add_student, bg='green', fg='white',
                  font=('Arial', 10, 'bold'), width=20).grid(row=len(fields) + 1, column=0, columnspan=2, pady=20)

    def add_student(self):
        data = {k: e.get() for k, e in self.entries.items()}
        if not data['name'] or not data['surname'] or not data['faculty']:
            messagebox.showwarning("Ноу", "Заполните имя, фамилию и факультет!!!!!!!")
            return
        group = self.group_cb.get()
        group_id = group.split(" - ")[0] if group else None
        self.system.add_student(data['name'], data['surname'], data['email'], data['phone'],
                                data['faculty'], data['date'], group_id, data['zachetka'])
        for e in self.entries.values():
            e.delete(0, tk.END)
        self.group_cb.set('')
        self.refresh_list()

    def setup_phone_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="☎ Управление телефонами")

        add_frame = tk.LabelFrame(frame, text="Добавить телефон", font=('Arial', 10, 'bold'))
        add_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(add_frame, text="ID студента:").grid(row=0, column=0, pady=5, padx=10)
        self.phone_sid = tk.Entry(add_frame, width=20)
        self.phone_sid.grid(row=0, column=1, pady=5, padx=10)
        tk.Label(add_frame, text="Телефон:").grid(row=1, column=0, pady=5, padx=10)
        self.new_phone = tk.Entry(add_frame, width=20)
        self.new_phone.grid(row=1, column=1, pady=5, padx=10)
        tk.Button(add_frame, text="Добавить", command=self.add_phone, bg='green', fg='white').grid(row=2, column=0,
                                                                                                  columnspan=2, pady=10)

        del_frame = tk.LabelFrame(frame, text="Удалить телефон", font=('Arial', 10, 'bold'))
        del_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(del_frame, text="ID студента:").grid(row=0, column=0, pady=5, padx=10)
        self.del_sid = tk.Entry(del_frame, width=20)
        self.del_sid.grid(row=0, column=1, pady=5, padx=10)
        tk.Label(del_frame, text="Индекс (0,1,2...):").grid(row=1, column=0, pady=5, padx=10)
        self.phone_idx = tk.Entry(del_frame, width=20)
        self.phone_idx.grid(row=1, column=1, pady=5, padx=10)
        tk.Button(del_frame, text="Удалить", command=self.del_phone, bg='red', fg='white').grid(row=2, column=0,
                                                                                                columnspan=2, pady=10)

        update_frame = tk.LabelFrame(frame, text="Обновить данные студента", font=('Arial', 10, 'bold'))
        update_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(update_frame, text="ID студента:").grid(row=0, column=0, pady=5, padx=10)
        self.upd_sid = tk.Entry(update_frame, width=20)
        self.upd_sid.grid(row=0, column=1, pady=5, padx=10)
        tk.Button(update_frame, text="Обновить", command=self.update_win, bg='orange', fg='white').grid(row=1, column=0,
                                                                                                        columnspan=2,
                                                                                                        pady=10)

        del_st_frame = tk.LabelFrame(frame, text="Удалить студента", font=('Arial', 10, 'bold'))
        del_st_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(del_st_frame, text="ID студента:").grid(row=0, column=0, pady=5, padx=10)
        self.del_sid2 = tk.Entry(del_st_frame, width=20)
        self.del_sid2.grid(row=0, column=1, pady=5, padx=10)
        tk.Button(del_st_frame, text="Удалить", command=self.del_student, bg='red', fg='white').grid(row=1, column=0,
                                                                                                     columnspan=2,
                                                                                                     pady=10)

    def add_phone(self):
        sid = self.phone_sid.get()
        phone = self.new_phone.get()
        if sid and phone:
            self.system.add_phone(int(sid), phone)
            self.phone_sid.delete(0, tk.END)
            self.new_phone.delete(0, tk.END)
            self.refresh_list()

    def del_phone(self):
        sid = self.del_sid.get()
        idx = self.phone_idx.get()
        if sid and idx:
            self.system.delete_phone(int(sid), int(idx))
            self.del_sid.delete(0, tk.END)
            self.phone_idx.delete(0, tk.END)
            self.refresh_list()

    def del_student(self):
        sid = self.del_sid2.get()
        if sid and messagebox.askyesno("Warning", f"Отчислить? {sid}?"):
            self.system.delete_student(int(sid))
            self.del_sid2.delete(0, tk.END)
            self.refresh_list()

    def update_win(self):
        sid = self.upd_sid.get()
        if not sid:
            messagebox.showwarning("Ноу", "Введите ID студента!")
            return
        win = tk.Toplevel(self.root)
        win.title("Обновление данных студента")
        win.geometry("350x350")

        entries = {}
        fields = ["name", "surname", "email", "faculty", "zachetka"]
        field_names = ["Имя", "Фамилия", "Email", "Факультет", "Зачетка"]

        for i, (f, label) in enumerate(zip(fields, field_names)):
            tk.Label(win, text=label + ":", font=('Arial', 10)).grid(row=i, column=0, pady=5, padx=10, sticky='e')
            e = tk.Entry(win, width=25, font=('Arial', 10))
            e.grid(row=i, column=1, pady=5, padx=10)
            entries[f] = e

        def save():
            data = {f: e.get() for f, e in entries.items() if e.get()}
            if data:
                self.system.update_student(int(sid), **data)
                win.destroy()
                self.upd_sid.delete(0, tk.END)
                self.refresh_list()

        tk.Button(win, text="Сохранить", command=save, bg='green', fg='white', font=('Arial', 10, 'bold')).grid(
            row=len(fields), column=0, columnspan=2, pady=20)

    def setup_search_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="☟ Поиск студентов")

        f = tk.Frame(frame)
        f.pack(pady=15)

        tk.Label(f, text="Искать по:", font=('Arial', 10)).pack(side='left')
        self.search_by = ttk.Combobox(f, values=["Имя", "Фамилия", "Email", "Телефон"], width=15)
        self.search_by.set("Имя")
        self.search_by.pack(side='left', padx=5)
        self.search_val = tk.Entry(f, width=30, font=('Arial', 10))
        self.search_val.pack(side='left', padx=5)
        tk.Button(f, text="Найти", command=self.search, bg='blue', fg='white', font=('Arial', 10, 'bold')).pack(
            side='left')
        result_frame = tk.Frame(frame)
        result_frame.pack(fill='both', expand=True, padx=10, pady=10)
        scrollbar = tk.Scrollbar(result_frame)
        scrollbar.pack(side='right', fill='y')
        self.search_txt = tk.Text(result_frame, height=25, width=110, font=('Arial', 10), yscrollcommand=scrollbar.set)
        self.search_txt.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.search_txt.yview)
        self.search_txt.insert(tk.END, "Введите данные и нажмите 'Найти'\n")

    def search(self):
        by = self.search_by.get()
        val = self.search_val.get()
        if not val:
            messagebox.showwarning("Ошибка", "Введите значение для поиска!")
            return
        res = self.system.find_student(by, val)

        self.search_txt.delete(1.0, tk.END)  # Очищаем

        if res:
            for s in res:
                self.search_txt.insert(tk.END,
                                       f"ID: {s[0]} | {s[1]} {s[2]} | {s[3]} | Тел: {s[4]} | {s[5]} | {s[6]} | Группа: {s[7]} | Зачетка: {s[8]}\n")
                self.search_txt.insert(tk.END, "-" * 90 + "\n")
        else:
            self.search_txt.insert(tk.END, "❌ Студенты не найдены!\n")

    def setup_list_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="☷ Список студентов")

        tk.Button(frame, text="⚉ Обновить список", command=self.refresh_list, bg='green', fg='white',
                  font=('Arial', 10, 'bold')).pack(pady=10)

        cols = ("ID", "Имя", "Фамилия", "Email", "Телефон", "Факультет", "Дата", "Группа", "Зачетка")
        self.tree = ttk.Treeview(frame, columns=cols, show='headings', height=20)
        widths = [50, 100, 100, 150, 100, 120, 100, 80, 100]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w)
        self.tree.pack(fill='both', expand=True, padx=10, pady=10)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)

        self.refresh_list()

    def refresh_list(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for s in self.system.get_all_students():
            self.tree.insert('', 'end', values=s)


# ЗАПУСК
if __name__ == "__main__":
    system = StudentSystem(conn)
    root = tk.Tk()
    app = StudentApp(root, system)
    root.protocol("WM_DELETE_WINDOW", lambda: (system.close(), root.destroy()))
    root.mainloop()
