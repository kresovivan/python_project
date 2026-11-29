from Bird import *

print("Экземпляры класса:", Bird.__doc__)

polly = Bird("Курлык-курлык!")
print("\nКоличество птиц: ", Bird.count)
print("Полли говорит:", polly.talk())

harry = Bird("Чик-чирик!")
print("\nКоличество птиц: ", Bird.count)
print("Гарри говорит:", harry.talk())
