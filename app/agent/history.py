_histories: dict[tuple[str, str], list] = {}

def load_history(user_id: str, chat_id: str) -> list:
    return _histories.setdefault((user_id, chat_id), [])

def save_history(user_id: str, chat_id: str, contents: list) -> None:
    _histories[(user_id, chat_id)] = contents