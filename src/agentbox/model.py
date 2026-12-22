from typing import Protocol


class Model(Protocol):

    def get_next_turn(self):
        ...


class ScriptedModel:

    def __init__(self, script: list):
        self.script = script
        self.current_turn = 0

    def get_next_turn(self):

        if self.current_turn >= len(self.script):
            return None

        turn = self.script[self.current_turn]
        self.current_turn += 1

        return turn
