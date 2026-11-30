from Man import *
from Hombre import *

"""
class Hombre(Person):
    #Производный класс, определяющий особсенности класса Hombre

    def speak(self, msg):
        print(self.name, ":\n\tHola!", msg)
"""

# Создание экземпляров каждого дочернего класса, инициализировав перемменнную атрибута имени
guy_1 = Man("Ричард")
guy_2 = Hombre("Рикардо")

guy_1.speak("It's beautiful evening")
Person.speak(guy_1)

guy_2.speak("Es una tarde hermosa")
Person.speak(guy_2)
