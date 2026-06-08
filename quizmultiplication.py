import random
while True:

    score = 0

    for i in range(10):
        a = random.randint(1, 10)
        b = random.randint(1, 10)

        correct = a * b

        answer = int(input(f"What is {a} x {b}? "))

        if answer == correct:
            print("Correct!")
            score += 1
        else:
            print(f"Wrong! The correct answer is {correct}.")

    print(f"\nFinal score: {score}/10")
    if score == 10:
        print("Excellent! Perfect score!")
    elif score >= 7:
        print("Great job!")
    elif score >= 4:
        print("Not bad!")
    else:
        print("Put the fries in the bag brotherman.")

    play_again = input("Play again? (yes/no): ")

    if play_again.lower() != "yes":
        print("Thanks for playing!")
        break
