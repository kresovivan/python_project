from Bird import *

chick = Bird("Пи-пи-пи!")
chick.age = "1 неделя"

print("Цыпленок говорит: ", chick.talk())
print("Возраст цыпленка: ", chick.age)
chick.age = "2 недели"
print("Сейчас цыпленку: ", chick.age)

setattr(chick, "age", "3 недели")
print("А вот сейчас цыпленку: ", chick.age)

print("\nАтриубты экземлпяра chick")
for attrib in dir(chick):
    if attrib[0] != "_":
        print(attrib, ":", getattr(chick, attrib))

delattr(chick, "age")
print("\nУ цыпленка есть атрибут возраста?", hasattr(chick, "age"))
