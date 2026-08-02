import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass
from typing import Optional

@dataclass
class Employee:
    id: Optional[int] = None
    name: str = ""
    email: str = ""
    phone: str = ""
    department: str = ""
    salary: float = 0.0
    attendance: str = "Absent"
    status: str = "Active"

class DatabaseManager:
    def __init__(self, db_name: str = "employees.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.init_db()

    def init_db(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                department TEXT NOT NULL,
                salary REAL NOT NULL,
                attendance TEXT DEFAULT 'Absent',
                status TEXT DEFAULT 'Active'
            )
        ''')
        self.conn.commit()

    def add_employee(self, emp: Employee) -> bool:
        try:
            self.cursor.execute('''
                INSERT INTO employees (name, email, phone, department, salary, attendance, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (emp.name, emp.email, emp.phone, emp.department, emp.salary, emp.attendance, emp.status))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def update_employee(self, emp: Employee) -> bool:
        self.cursor.execute('''
            UPDATE employees SET name=?, email=?, phone=?, department=?, salary=?, attendance=?, status=?
            WHERE id=?
        ''', (emp.name, emp.email, emp.phone, emp.department, emp.salary, emp.attendance, emp.status, emp.id))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def delete_employee(self, emp_id: int) -> bool:
        self.cursor.execute('DELETE FROM employees WHERE id=?', (emp_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def get_all_employees(self) -> list:
        self.cursor.execute('SELECT * FROM employees')
        return [Employee(id=r[0], name=r[1], email=r[2], phone=r[3], department=r[4],
                         salary=r[5], attendance=r[6], status=r[7]) for r in self.cursor.fetchall()]

    def search_employees(self, query: str) -> list:
        self.cursor.execute('''
            SELECT * FROM employees WHERE name LIKE ? OR email LIKE ?
        ''', (f'%{query}%', f'%{query}%'))
        return [Employee(id=r[0], name=r[1], email=r[2], phone=r[3], department=r[4],
                         salary=r[5], attendance=r[6], status=r[7]) for r in self.cursor.fetchall()]

    def get_employee_by_id(self, emp_id: int) -> Optional[Employee]:
        self.cursor.execute('SELECT * FROM employees WHERE id=?', (emp_id,))
        r = self.cursor.fetchone()
        if r:
            return Employee(id=r[0], name=r[1], email=r[2], phone=r[3], department=r[4],
                            salary=r[5], attendance=r[6], status=r[7])
        return None

    def close(self):
        self.conn.close()

class EmployeeManagementGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Office Employee Management System")
        self.root.geometry("1000x700")
        self.root.configure(bg="#2b2b2b")

        self.db = DatabaseManager()
        self.selected_emp = None

        self.setup_styles()
        self.create_widgets()
        self.load_employees()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Title.TLabel", background="#2b2b2b", foreground="#ffffff", font=("Arial", 16, "bold"))
        style.configure("Header.TLabel", background="#2b2b2b", foreground="#4da6ff", font=("Arial", 12, "bold"))
        style.configure("Treeview", background="#3c3c3c", foreground="#ffffff", fieldbackground="#3c3c3c")
        style.configure("Treeview.Heading", background="#4da6ff", foreground="#ffffff", font=("Arial", 10, "bold"))

    def create_widgets(self):
        # Title
        title = ttk.Label(self.root, text="Employee Management", style="Title.TLabel")
        title.pack(pady=10)

        # Search
        search_frame = tk.Frame(self.root, bg="#2b2b2b")
        search_frame.pack(pady=5)
        tk.Label(search_frame, text="Search:", bg="#2b2b2b", fg="#ffffff", font=("Arial", 10)).pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, bg="#3c3c3c", fg="#ffffff", font=("Arial", 10))
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind('<KeyRelease>', self.on_search)
        tk.Button(search_frame, text="Clear", command=self.clear_search, bg="#4da6ff", fg="#ffffff",
                  font=("Arial", 10)).pack(side=tk.LEFT, padx=5)

        # Buttons
        btn_frame = tk.Frame(self.root, bg="#2b2b2b")
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Add Employee", command=self.show_add_form, bg="#28a745", fg="#ffffff",
                  font=("Arial", 10, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Update", command=self.show_update_form, bg="#007bff", fg="#ffffff",
                  font=("Arial", 10, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Delete", command=self.delete_employee, bg="#dc3545", fg="#ffffff",
                  font=("Arial", 10, "bold"), width=12).pack(side=tk.LEFT, padx=5)

        # Table
        tree_frame = tk.Frame(self.root, bg="#2b2b2b")
        tree_frame.pack(expand=True, fill="both", padx=10, pady=10)
        self.tree = ttk.Treeview(tree_frame, columns=("ID", "Name", "Email", "Phone", "Dept", "Salary", "Attendance", "Status"), show="headings", height=15)
        self.tree.heading("ID", text="ID")
        self.tree.heading("Name", text="Name")
        self.tree.heading("Email", text="Email")
        self.tree.heading("Phone", text="Phone")
        self.tree.heading("Dept", text="Department")
        self.tree.heading("Salary", text="Salary")
        self.tree.heading("Attendance", text="Attendance")
        self.tree.heading("Status", text="Status")
        self.tree.column("ID", width=50)
        self.tree.column("Name", width=120)
        self.tree.column("Email", width=150)
        self.tree.column("Phone", width=100)
        self.tree.column("Dept", width=100)
        self.tree.column("Salary", width=80)
        self.tree.column("Attendance", width=90)
        self.tree.column("Status", width=80)
        self.tree.pack(side=tk.LEFT, expand=True, fill="both")
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)

    def load_employees(self, emps=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
        emps = emps or self.db.get_all_employees()
        for emp in emps:
            self.tree.insert("", "end", values=(emp.id, emp.name, emp.email, emp.phone, emp.department,
                                                f"${emp.salary:.2f}", emp.attendance, emp.status))

    def on_search(self, event=None):
        query = self.search_var.get()
        if query:
            emps = self.db.search_employees(query)
        else:
            emps = self.db.get_all_employees()
        self.load_employees(emps)

    def clear_search(self):
        self.search_var.set("")
        self.load_employees()

    def on_tree_select(self, event):
        selected = self.tree.selection()
        if selected:
            item = self.tree.item(selected[0])
            emp_id = int(item['values'][0])
            self.selected_emp = self.db.get_employee_by_id(emp_id)

    def show_add_form(self):
        self.show_form("Add Employee", self.add_employee)

    def show_update_form(self):
        if not self.selected_emp:
            messagebox.showwarning("Warning", "Select an employee first.")
            return
        self.show_form("Update Employee", self.update_employee)

    def show_form(self, title: str, callback):
        form = tk.Toplevel(self.root)
        form.title(title)
        form.geometry("400x500")
        form.configure(bg="#2b2b2b")
        form.transient(self.root)
        form.grab_set()

        emp = self.selected_emp if callback == self.update_employee else Employee()

        entries = {}
        fields = [("Name", "name"), ("Email", "email"), ("Phone", "phone"), ("Department", "department")]
        for i, (label, attr) in enumerate(fields):
            tk.Label(form, text=label + ":", bg="#2b2b2b", fg="#ffffff", font=("Arial", 10)).pack(pady=5)
            entry = tk.Entry(form, bg="#3c3c3c", fg="#ffffff", font=("Arial", 10), width=30)
            entry.insert(0, getattr(emp, attr))
            entry.pack()
            entries[attr] = entry

        tk.Label(form, text="Salary:", bg="#2b2b2b", fg="#ffffff", font=("Arial", 10)).pack(pady=5)
        salary_entry = tk.Entry(form, bg="#3c3c3c", fg="#ffffff", font=("Arial", 10), width=30)
        salary_entry.insert(0, str(emp.salary))
        salary_entry.pack()
        entries['salary'] = salary_entry

        for label, attr in [("Attendance", "attendance"), ("Status", "status")]:
            tk.Label(form, text=label + ":", bg="#2b2b2b", fg="#ffffff", font=("Arial", 10)).pack(pady=5)
            var = tk.StringVar(value=getattr(emp, attr))
            combo = ttk.Combobox(form, textvariable=var, values=["Present", "Absent"] if attr == "attendance" else ["Active", "Inactive"],
                                 state="readonly", width=27)
            combo.pack()
            entries[attr] = var

        def submit():
            try:
                new_emp = Employee(
                    id=emp.id,
                    name=entries['name'].get(),
                    email=entries['email'].get(),
                    phone=entries['phone'].get(),
                    department=entries['department'].get(),
                    salary=float(entries['salary'].get()),
                    attendance=entries['attendance'].get(),
                    status=entries['status'].get()
                )
                if callback(new_emp):
                    messagebox.showinfo("Success", "Employee saved!")
                    self.load_employees()
                    form.destroy()
                else:
                    messagebox.showerror("Error", "Email already exists or invalid data.")
            except ValueError:
                messagebox.showerror("Error", "Invalid salary.")

        tk.Button(form, text="Save", command=submit, bg="#28a745", fg="#ffffff",
                  font=("Arial", 12, "bold"), width=20).pack(pady=20)

    def add_employee(self, emp: Employee) -> bool:
        return self.db.add_employee(emp)

    def update_employee(self, emp: Employee) -> bool:
        return self.db.update_employee(emp)

    def delete_employee(self):
        if not self.selected_emp:
            messagebox.showwarning("Warning", "Select an employee first.")
            return
        if messagebox.askyesno("Confirm", f"Delete {self.selected_emp.name}?"):
            if self.db.delete_employee(self.selected_emp.id):
                messagebox.showinfo("Success", "Employee deleted.")
                self.load_employees()
                self.selected_emp = None

    def on_close(self):
        self.db.close()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = EmployeeManagementGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

if __name__ == "__main__":
    main()