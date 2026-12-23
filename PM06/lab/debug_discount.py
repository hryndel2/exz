"""3.21. Учебный дефект. Запуск из lab — python -m pdb debug_discount.py"""
from vector import discount_total


def old_total(price, qty, percent):
    subtotal = price * qty
    result = subtotal - subtotal * (percent // 100)
    return result


if __name__ == "__main__":
    print("До", old_total(10000, 3, 10))
    print("После", discount_total(10000, 3, 10))
