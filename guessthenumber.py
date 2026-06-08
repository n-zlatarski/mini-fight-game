import random

secret_number = random.randint(1, 500)
attempts = 0


def random_number():
    return random.randint(1, 500)


while True:
    try:
        number = int(input("Please guess the random number (1-500): "))
    except ValueError:
        print("Invalid input. Please enter a number between 1 and 500.")
        continue

    attempts += 1
    if secret_number == 67:
        print("SIX SEEEVEN")
    else:
        print("Not six seven Sadge.")
    if number == secret_number:
        print(
            f"Congratulations! You guessed the correct number in {attempts} attempts!")
        break
    elif number < secret_number:
        print("Too low! Try again.")
    else:
        print("Too high! Try again.")
