"""
Отрывок из баллады Редингской тюрьмы
"""

import os

file_path = r"C:\Python\PythonProject\python_project\python_mike_mcgrath\poem.txt"
poem = "Нет, не смотрел никто из нас\n"
poem += "Но с таской в глазах\n"
poem += "На лоскуток платка\n"
poem += "В тюремных небесах\n"

with open(file_path, "w") as file:
    file.write(poem)

file.close()
file = open(file_path, "r")

for line in file:
    print(line, end="")
file.close()

file = open(file_path, "a")
file.write("Оскар Уайльд")
file.close()
