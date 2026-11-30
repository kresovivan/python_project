from Person import *


class Hombre(Person):
    """Производный класс, определяющий особсенности класса Hombre"""

    def speak(self, msg):
        print(self.name, ":Hola!", msg)
