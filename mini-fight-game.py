def classtype():
    print("Please choose Archer, Warrior, or Mage.")
    hero_class = str(input("Enter hero's class: "))
    if hero_class == "Archer":
        print("You have chosen Archer class.")
    elif hero_class == "Warrior":
        print("You have chosen Warrior class.")
    elif hero_class == "Mage":
        print("You have chosen Mage class.")
    else:
        print("Invalid class. Please choose Archer, Warrior, or Mage.")
    return hero_class


def hero_stats(hero_class):
    if hero_class == "Archer":
        health, strength, agility, attack, defense = 100, 30, 90, 40, 20
    elif hero_class == "Warrior":
        health, strength, agility, attack, defense = 120, 90, 30, 90, 60
    elif hero_class == "Mage":
        health, strength, agility, attack, defense = 80, 20, 100, 50, 20
    else:
        print("Invalid class. Cannot assign stats.")
        return
    print(
        f"Health: {health} | Strength: {strength} | Agility: {agility} | Attack: {attack} | Defense: {defense}")


def boss(hero_class):
    boss_name = "Elden Lord"
    boss_health = 500
    boss_strength = 200
    boss_agility = 20
    boss_attack = 180
    boss_defense = 100
    print(f"Boss: {boss_name} | Health: {boss_health} | Strength: {boss_strength} | Agility: {boss_agility} | Attack: {boss_attack} | Defense: {boss_defense}")

    if hero_class == "Archer":
        print("1. Quick Arrow Shot (15 damage)")
        print("2. Multi-Shot (50 damage)")
        print("3. Power Shot (80 damage)")
        print("4. Enchanted Crystal Arrow - Special (120 damage)")
    elif hero_class == "Warrior":
        print("1. Quick Attack (20 damage)")
        print("2. Heavy Swing (60 damage)")
        print("3. Spin Slash (90 damage)")
        print("4. Berserker Rage - Special (150 damage)")
    elif hero_class == "Mage":
        print("1. Fireball (15 damage)")
        print("2. Light Binding (40 damage)")
        print("3. Lightning Bolt (90 damage)")
        print("4. Final Spark - Special (130 damage)")

    damage_numbers = {
        "Archer":  {"1": 15, "2": 50, "3": 80, "4": 120},
        "Warrior": {"1": 20, "2": 60, "3": 90, "4": 150},
        "Mage":    {"1": 15, "2": 40, "3": 90, "4": 130},
    }

    while boss_health > 0:
        attack_choice = input("Choose your attack (1-4): ")
        damage = damage_numbers[hero_class].get(attack_choice)
        if damage:
            boss_health = max(0, boss_health - damage)
            print(
                f"You dealt {damage} damage! Boss health is now {boss_health}.")
        else:
            print("Invalid choice, try again!")

    print("You defeated the Elden Lord!")


chosen_class = classtype()
hero_stats(chosen_class)
boss(chosen_class)
