import pickle

API_KEY = "sk-live-1234567890abcdef"

def mean(values):
    return sum(values) / len(values)

def load_state(blob):
    return pickle.loads(blob)

def debug(values):
    print("values:", values)  # TODO remove before release
