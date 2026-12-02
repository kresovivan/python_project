# This is a Python comment in my first Python app
# This variable contins an integer
quantity = 14
# This variable contaons a float
unit_price = 26.99
# This v ariable contains the result of multyplying quantity on unit_price
extended_price = quantity * unit_price
# show results
print(extended_price)



unit_price = 49.95
quantity = 32
sales_tax_rate = 0.065
subtotal = quantity * unit_price
sales_tax = sales_tax_rate * subtotal
total = subtotal + sales_tax

s_subtotal = "$"+ f"{subtotal:,.2f}"
s_sales_tax = "$"+ f"{sales_tax:,.2f}"
s_total = "$"+ f"{total:,.2f}"

output = f"""
Subtotal:   {s_subtotal:>9}
Sales Tax:  {s_sales_tax:>9}
Total:      {s_total:>9}
"""
print(output)