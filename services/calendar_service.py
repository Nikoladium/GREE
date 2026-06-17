from models import department_repository, reservation_repository


def fetch_day_reservation_summary(day_date):
    return reservation_repository.fetch_day_reservation_summary(day_date)


def fetch_month_reservation_summaries(year, month):
    return reservation_repository.fetch_month_reservation_summaries(year, month)


def fetch_spaces():
    return reservation_repository.fetch_spaces()


def fetch_day_reservations(day_date):
    return reservation_repository.fetch_day_reservations(day_date)


def fetch_departments():
    return department_repository.fetch_departments()


def fetch_responsibles():
    return reservation_repository.fetch_responsibles()


def fetch_requesters():
    return reservation_repository.fetch_requesters()


def fetch_event_types():
    return reservation_repository.fetch_event_types()


def fetch_event_extras(event_id):
    return reservation_repository.fetch_event_extras(event_id)


def fetch_intolerances():
    return reservation_repository.fetch_intolerances()
