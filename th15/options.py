from dataclasses import dataclass

from Options import Choice, DeathLink, PerGameCommonOptions, Range, Toggle, DefaultOnToggle


class Difficulty(Choice):
    """Difficulty you play in Practice Start. The others stay locked,
    unless you turn on Higher Difficulties."""
    display_name = "Difficulty"
    option_easy = 0
    option_normal = 1
    option_hard = 2
    option_lunatic = 3
    default = 1


class HigherDifficulties(Toggle):
    """Also open every difficulty above the chosen one. They count for the same checks."""
    display_name = "Higher Difficulties"


class ExtraStage(DefaultOnToggle):
    """Add the Extra Stage: one item that unlocks it, and two checks for each character.
    Always on if the goal needs Hecatia."""
    display_name = "Extra Stage"


class Goal(Choice):
    """What you must clear to win.
    Junko: Stage 6. Hecatia: the Extra Stage. Both: Stage 6 and the Extra Stage."""
    display_name = "Goal"
    option_junko = 0
    option_hecatia = 1
    option_both = 2
    default = 0


class StartingCharacter(Choice):
    """Character you start with. The other three are items."""
    display_name = "Starting Character"
    option_reimu = 0
    option_marisa = 1
    option_sanae = 2
    option_reisen = 3
    default = "random"


class StartingStages(Range):
    """How many stages are open from the start."""
    display_name = "Starting Stages"
    range_start = 2
    range_end = 5
    default = 2


class StartingLives(Range):
    """Spare lives before any life items (6 more are in the pool, up to 8 in total)."""
    display_name = "Starting Lives"
    range_start = 0
    range_end = 8
    default = 2


class GoalCharacters(Range):
    """Clear the goal stage with this many different characters to win."""
    display_name = "Goal Characters"
    range_start = 1
    range_end = 4
    default = 1


class DeathLinkAmnesty(Range):
    """How many times you must die before a death is sent to others.
    0 or 1 sends every death, 3 sends every third one. Can be changed later in the client."""
    display_name = "DeathLink Amnesty"
    range_start = 0
    range_end = 10
    default = 0


@dataclass
class Touhou15Options(PerGameCommonOptions):
    difficulty: Difficulty
    higher_difficulties: HigherDifficulties
    extra_stage: ExtraStage
    starting_character: StartingCharacter
    starting_stages: StartingStages
    starting_lives: StartingLives
    goal: Goal
    goal_characters: GoalCharacters
    death_link: DeathLink
    death_link_amnesty: DeathLinkAmnesty
