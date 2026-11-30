"""

describe(dolly)
         │
         ▼
   obj = dolly
         │
         ├── obj.talk()  =  dolly.talk()  →  Кря-кря!
         └── obj.coat()  =  dolly.coat()  →  Перья



describe(monty)
         │
         ▼
   obj = monty
         │
         ├── obj.talk()  =  monty.talk()  →  Пи-пи!
         └── obj.coat()  =  monty.coat()  →  Шерсть

"""

from Duck import *
from Mouse import *


def describe(obj):
    obj.talk()
    obj.coat()


dolly = Duck()
monty = Mouse()

describe(dolly)
describe(monty)
