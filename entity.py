def update(self, world):
    # increase needs using species params or defaults
    spec = SPECIES.get(self.species_id, {})
    self.hunger += spec.get("hunger_rate", 0.1)
    self.thirst += spec.get("thirst_rate", 0.08)
    self.age += 1

    # simple priority: drink > eat > reproduce > wander
    if self.thirst > spec.get("thirst_threshold", 2.5):
        # find water
        pos = world.find_nearest_water(self.x, self.y, search_radius=spec.get("vision_range", 4))
        if pos:
            tx, ty = pos
            self.move_towards(tx, ty, world)
            self.action_state = "drink"
            if world.has_water_at(self.x, self.y):
                self.drink(spec)
        else:
            self.wander(world)
            self.action_state = "searching_water"

    elif self.hunger > spec.get("hunger_threshold", 2.5):
        food_ent = world.find_nearest_food(self.x, self.y, self.species_id, search_radius=spec.get("vision_range",4))
        if food_ent:
            self.move_towards(food_ent.x, food_ent.y, world)
            self.action_state = "forage"
            if self.x == food_ent.x and self.y == food_ent.y:
                # consume: species-specific effect. plants: reduce biomass; animals: kill entity
                if food_ent.species_id == "berry_bush":
                    # plant consumption: reduce biomass
                    cur = world.get_biomass_at(self.x, self.y)
                    world.set_biomass_at(self.x, self.y, max(0, cur - 1.0))
                    self.hunger = max(0, self.hunger - 2.5)
                else:
                    # predator consume animal
                    world.remove_entity(food_ent.id, food_ent.x, food_ent.y)
                    self.hunger = max(0, self.hunger - 4.0)
        else:
            self.wander(world)
            self.action_state = "searching_food"

    elif self.energy_for_reproduction(): # implement per your class
        self.reproduce(world)
        self.action_state = "reproduce"

    else:
        # social / idle behaviors — use an action template if available
        self.wander(world)
        self.action_state = "idle"
