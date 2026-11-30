from Person import *


class Man(Person):
    """Производный класс, определяющий особсенности класса Man"""

    def speak(self, msg):
        print(self.name, ":Hello!", msg)
