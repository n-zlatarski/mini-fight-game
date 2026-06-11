import random


def classtype():
    print("Please choose Archer, Warrior, or Mage.")
    hero_class = input("Enter hero's class: ")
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


def get_stamina(hero_class):
    stamina_pool = {
        "Archer":  190,
        "Warrior": 250,
        "Mage":    180,
    }
    stamina_costs = {
        "Archer":  {"1": 10, "2": 20, "3": 40, "4": 60},
        "Warrior": {"1": 20, "2": 30, "3": 45, "4": 100},
        "Mage":    {"1": 10, "2": 20, "3": 20, "4": 70},
    }
    current_stamina = stamina_pool[hero_class]
    costs = stamina_costs[hero_class]
    print(f"Stamina: {current_stamina}")
    return current_stamina, costs


def hero_health(hero_class):
    health_pool = {
        "Archer":  100,
        "Warrior": 120,
        "Mage":    80,
    }
    current_health = health_pool[hero_class]
    return current_health


def boss(hero_class, current_stamina, stamina_costs, current_health):

    boss_name = "Elden Lord"
    boss_health = 500
    boss_strength = 200
    boss_agility = 20
    boss_attack = 180
    boss_defense = 100
    print(f"\nBoss: {boss_name} | Health: {boss_health} | Strength: {boss_strength} | Agility: {boss_agility} | Attack: {boss_attack} | Defense: {boss_defense} | Hero Health: {current_health}")

    if hero_class == "Archer":
        print("1. Quick Arrow Shot (15 dmg | 10 stamina)")
        print("2. Multi-Shot (50 dmg | 20 stamina)")
        print("3. Power Shot (80 dmg | 40 stamina)")
        print("4. Enchanted Crystal Arrow - Special (120 dmg | 60 stamina)")
    elif hero_class == "Warrior":
        print("1. Quick Attack (20 dmg | 20 stamina)")
        print("2. Heavy Swing (60 dmg | 30 stamina)")
        print("3. Spin Slash (90 dmg | 45 stamina)")
        print("4. Berserker Rage - Special (150 dmg | 100 stamina)")
    elif hero_class == "Mage":
        print("1. Fireball (15 dmg | 10 stamina)")
        print("2. Light Binding (40 dmg | 20 stamina)")
        print("3. Lightning Bolt (90 dmg | 20 stamina)")
        print("4. Final Spark - Special (130 dmg | 70 stamina)")

    damage_numbers = {
        "Archer":  {"1": 15, "2": 50, "3": 80, "4": 120},
        "Warrior": {"1": 20, "2": 60, "3": 90, "4": 150},
        "Mage":    {"1": 15, "2": 40, "3": 90, "4": 130},
    }

    while boss_health > 0 and current_health > 0:
        print(
            f"\nCurrent Health: {current_health} | Current Stamina: {current_stamina}")

        if current_stamina <= 0:
            skip_turn = input(
                "You are out of stamina! Skip turn to recover 40 stamina? (y/n): ")
            if skip_turn.lower() == "y":
                current_stamina += 40
                print(
                    f"You recovered stamina! Stamina is now {current_stamina}.")
                continue
            else:
                print(
                    "You chose not to recover. You may not have enough stamina for your attack!")

        attack_choice = input("Choose your attack (1-4): ")

        damage = damage_numbers[hero_class].get(attack_choice)
        cost = stamina_costs.get(attack_choice)

        if damage is None:
            print("Invalid choice, try again!")
            continue

        if current_stamina < cost:
            print(f"Not enough stamina! (Need {cost}, have {current_stamina})")
            continue

        current_stamina -= cost
        boss_health = max(0, boss_health - damage)
        print(
            f"You dealt {damage} damage! Boss health: {boss_health} | Stamina left: {current_stamina}")

        boss_damage = random.randint(0, 30)
        current_health -= boss_damage
        print(
            f"The {boss_name} attacks back and deals {boss_damage} damage! Your health: {current_health}")

        if boss_health <= 0:
            print("\nYou defeated the Elden Lord!")
        elif current_health <= 0:
            print("\nYou were defeated by the Elden Lord!")


chosen_class = classtype()
hero_stats(chosen_class)
current_stamina, stamina_costs = get_stamina(chosen_class)
current_health = hero_health(chosen_class)
boss(chosen_class, current_stamina, stamina_costs, current_health)
