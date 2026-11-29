"""
Экземпляр объекта класса - это всего лишь копия шаблона,
создающаяся при вызове конструктиора класса, где в круглых скобках указывается
необходимое количество параметров


class Order:
    def add(self, product, qty, price):
        print(self, product, qty, price)

o = Order()
o.add("Хлеб", 2, 50)

Python превращает это в:
Order.add( o , "Хлеб", 2,  50 )
#          ^    ^      ^    ^
#          |    |      |    |
#        self product qty price

"""


class Bird:
    """Класс, определяющий особенность птицы"""

    count = 0

    # Метод инициализации класса
    def __init__(self, chat):
        self.sound = chat
        Bird.count += 1

    def talk(self):
        return self.sound
