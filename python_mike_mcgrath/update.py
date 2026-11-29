text = "Пролетарии всех стран объединяйтесь"
text += " из Манифеста коммунистической парти"

with open("update.txt", "w") as file:
    file.write(text)
    print("\nФайл сейчас закрыт?: ", file.closed)
print("\nФайл сейчас закрыт?: ", file.closed)


with open("update.txt", "r+") as file:
    text = file.read()
    print("\nПоказать текст: ", text)
    print("Позиция курсора в файле на данный момент: ", file.tell())
    position = file.seek(33)
    print("Позиция курсора в файле на данный момент: ", file.tell())
    file.write("All lands")
    file.seek(61)
    file.write("Карл Маркс")
    file.seek(0)
    text = file.read()
    print("\nCтроки: ", text)
