number1 = float(input("Enter the first number: "))
number2 = float(input("Enter the second number: "))

operator = input("Enter the operator (+, -, *, /, %, //, **): ")
if operator == "/" and number2 == 0:
    print("Error: Division by zero is not allowed.")
else:
    if operator == "+":
        result = number1 + number2
    elif operator == "-":
        result = number1 - number2
    elif operator == "*":
        result = number1 * number2
    elif operator == "/":
        result = number1 / number2
    elif operator == "%":
        result = number1 % number2
    elif operator == "//":
        result = number1 // number2
    elif operator == "**":
        result = number1 ** number2

while True:
    continue_calculation = input(
        "Do you want to perform another calculation? (yes/no): ").lower()
    if continue_calculation == "yes":
        number1 = float(input("Enter the first number: "))
        number2 = float(input("Enter the second number: "))
        operator = input("Enter the operator (+, -, *, /, %, //, **): ")
        if operator == "/" and number2 == 0:
            print("Error: Division by zero is not allowed.")
        else:
            if operator == "+":
                result = number1 + number2
            elif operator == "-":
                result = number1 - number2
            elif operator == "*":
                result = number1 * number2
            elif operator == "/":
                result = number1 / number2
            elif operator == "%":
                result = number1 % number2
            elif operator == "//":
                result = number1 // number2
            elif operator == "**":
                result = number1 ** number2
            print("Result:", result)
    elif continue_calculation == "no":
        print("Goodbye!")
        break
    else:
        print("Invalid input. Please enter 'yes' or 'no'.")
print("Result:", result)
