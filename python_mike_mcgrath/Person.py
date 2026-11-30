"""Базовый класс Person, определяющий характерные особенности человека"""


class Person:

    def __init__(self, name):
        self.name = name

    def speak(self, msg="Вызов базового класса"):
        print(self.name, msg)
