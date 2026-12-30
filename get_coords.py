import pyautogui
import time

print("Наведите курсор мыши на кнопку ':' в приложении Happ.")
print("У вас есть 5 секунд...")
time.sleep(5)
x1, y1 = pyautogui.position()
print(f"✅ Координаты кнопки ':': x={x1}, y={y1}")


print("\nТеперь наведите курсор на кнопку 'Удалить'.")
print("У вас есть 5 секунд...")
time.sleep(5)
x2, y2 = pyautogui.position()
print(f"✅ Координаты кнопки 'Удалить': x={x1}, y={y1}")

print("\nТеперь наведите курсор на кнопку 'Из буфера'.")
print("У вас есть 5 секунд...")
time.sleep(5)
x3, y3 = pyautogui.position()
print(f"✅ Координаты кнопки 'Из буфера': x={x2}, y={y2}")