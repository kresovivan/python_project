from tkinter import *
import tkinter.messagebox as box

window = Tk()
window.title("Пример окна списка")
frame = Frame(window)

lst = Listbox(frame)
lst.insert(1, "HTML in easy steps")
lst.insert(2, "CSS un easy steps")
lst.insert(3, "JavaScript in easy steps")


def dialog():
    box.showinfo("Selection", "Your Choice: " + lst.get(lst.curselection()))


btn = Button(frame, text="Выберите один из вариантов", command=dialog)
btn.pack(side=RIGHT, padx=5)
lst.pack(side=LEFT)
frame.pack(padx=30, pady=30)
window.mainloop()
