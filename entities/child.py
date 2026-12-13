from datetime import date, timedelta
from typing import List, Optional
from uuid import uuid4

from dateutil.relativedelta import relativedelta

from .calendar_config import HOLIDAYS


class Child:
    """A full-time child and their reference journey through the three levels.

    Transition dates are the first day in the next level. departure_date is
    the last day of attendance at the daycare, inclusive.
    Unknown future assignments and dates may remain None.
    """

    def __init__(self, name: str, date_of_birth: date,
                 child_id: Optional[str] = None,
                 departure_date: Optional[date] = None):
        self.child_id = child_id if child_id is not None else str(uuid4())
        self.name = name
        self.date_of_birth = date_of_birth
        self.departure_date = departure_date
        self.infant = {"classroom": None, "start_date": None, "transition_date": None}
        self.toddler = {"classroom": None, "start_date": None, "transition_date": None}
        self.preschool = {"classroom": None, "start_date": None, "transition_date": None}

    def modify_date_of_birth(self, date: date):
        self.date_of_birth = date

    def modify_departure_date(self, departure_date: Optional[date]):
        """Set, correct or clear the inclusive last day at the daycare."""
        self.departure_date = departure_date

    def add_infant(self, classroom: Optional[str], start_date: Optional[date],
                   transition_date: Optional[date] = None):
        self.infant = {"classroom": classroom, "start_date": start_date,
                       "transition_date": transition_date}

    def add_toddler(self, classroom: Optional[str], start_date: Optional[date],
                    transition_date: Optional[date] = None):
        self.toddler = {"classroom": classroom, "start_date": start_date,
                        "transition_date": transition_date}

    def add_preschool(self, classroom: Optional[str], start_date: Optional[date],
                      transition_date: Optional[date] = None):
        """Assign Preschool; use departure_date for a definitive departure.

        transition_date is temporarily retained for existing callers of
        Classroom and Daycare, pending their migration to departure_date.
        """
        self.preschool = {"classroom": classroom, "start_date": start_date,
                          "transition_date": transition_date}

    def compute_age_in_months(self, current_date: date) -> int:
        """Return age in completed calendar months."""
        delta = relativedelta(current_date, self.date_of_birth)
        return delta.years * 12 + delta.months

    def validate_journey(self) -> List[str]:
        """Report date inconsistencies without modifying the journey.

        Transitions must be on an open Monday, or on an open Tuesday when
        the preceding Monday is in HOLIDAYS. This does not constrain initial
        entry or definitive departure dates.
        Missing future data is allowed. Classroom existence, age limits and
        capacity are checked outside Child. An empty result means no date
        inconsistency was found; it does not imply a complete journey.
        """
        errors = []
        stages = [("INFANT", self.infant), ("TODDLER", self.toddler),
                  ("PRESCHOOL", self.preschool)]
        previous_start = None
        previous_level = None

        if (self.departure_date is not None
                and self.departure_date < self.date_of_birth):
            errors.append("La date de départ précède la naissance.")

        for index, (level, stage) in enumerate(stages):
            start = stage["start_date"]
            transition = stage["transition_date"]
            if start is not None:
                if start < self.date_of_birth:
                    errors.append(f"{level} : la date d'entrée précède la naissance.")
                if self.departure_date is not None and start > self.departure_date:
                    errors.append(f"{level} : la date d'entrée suit le départ de la crèche.")
                if previous_start is not None and start <= previous_start:
                    errors.append(f"{level} : l'entrée doit suivre celle en {previous_level}.")
                previous_start, previous_level = start, level

            if transition is not None:
                if transition < self.date_of_birth:
                    errors.append(f"{level} : la transition précède la naissance.")
                if start is not None and transition <= start:
                    errors.append(f"{level} : la transition doit suivre la date d'entrée.")
                if index < len(stages) - 1:
                    valid_weekday = (
                        transition.weekday() == 0
                        or (transition.weekday() == 1
                            and transition - timedelta(days=1) in HOLIDAYS)
                    )
                    if not valid_weekday or transition in HOLIDAYS:
                        errors.append(
                            f"{level} : la transition doit avoir lieu un lundi ouvert, "
                            "ou le mardi ouvert si le lundi est férié ou fermé."
                        )
                    next_level, next_stage = stages[index + 1]
                    next_start = next_stage["start_date"]
                    if next_start is not None and transition != next_start:
                        errors.append(
                            f"{level} : la transition doit correspondre à l'entrée en {next_level}."
                        )
        return errors
