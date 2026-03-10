""" MiniVenmo - Models and Core Logic """
from datetime import datetime

class CreditCard:
    def __init__(self, number: str, owner=None):
        if not self._validate(number):
            raise ValueError(f"Invalid credit card number: {number}")
        self.number = number
        self.owner = owner

    @staticmethod
    def _validate(number: str) -> bool:
        """Validate credit card using Luhn's algorithm."""
        digits = [int(d) for d in number if d.isdigit()]
        if len(digits) < 13:
            return False
        checksum = 0
        reverse = digits[::-1]
        for i, d in enumerate(reverse):
            if i % 2 == 1:
                d *= 2
                if d > 9:
                    d -= 9
            checksum += d
        return checksum % 10 == 0

    def charge(self, amount: float) -> bool:
        """Simulate charging the credit card."""
        if amount <= 0:
            return False
        # In a real app, this would call a payment processor
        return True  # Assume charge is always successful for this simulation
    
    def __repr__(self):
        return f"CreditCard(****{self.number[-4:]})"

class Payment:
    def __init__(self, sender, receiver, amount: float, note: str):
        self.sender = sender
        self.receiver = receiver    
        self.amount = amount
        self.note = note
        self.timestamp = datetime.now()

    def __repr__(self):
        return (
            f"{self.sender.name} paid {self.receiver.name} "
            f"${self.amount:.2f} for {self.note} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        )


class User:
    def __init__(self, name: str, balance: float = 0.0, credit_card: CreditCard = None):
        self.name = name
        self.balance = balance
        self.credit_card = credit_card

        if credit_card:
            credit_card.owner = self
        self.friends = []
        self.feed = []

    def pay(self, target, amount: float, note: str) -> Payment:
        """Pay another user or a business."""
        if amount <= 0:
            raise ValueError("Payment amount must be positive.")
        if target is self:
            raise ValueError("Cannot pay yourself.")

        if self.balance >= amount:
            self.balance -= amount
            target.balance += amount
        elif self.credit_card:
            if not self.credit_card.charge(amount):
                raise ValueError("Credit card charge failed.")
            target.balance += amount
        else:
            raise ValueError(f"{self.name}: Insufficient funds and no credit card available.")

        payment = Payment(sender=self, receiver=target, amount=amount, note=note)
        self.feed.append(payment)
        target.feed.append(payment)
        return payment

    def add_friend(self, friend) -> None:
        """Add a friend to the user's friend list."""
        if friend is self:
            raise ValueError("Cannot add yourself as a friend.")
        if friend not in self.friends:
            self.friends.append(friend)
            self.feed.append(("friend", self, friend, datetime.now()))
        if self not in friend.friends:
            friend.friends.append(self)
            friend.feed.append(("friend", friend, self, datetime.now()))

    def retrieve_activity(self) -> list:
        """Retrieve the user's activity feed."""
        return self.feed

    def __repr__(self):
        return f"User({self.name}, Balance: ${self.balance:.2f})"

class MiniVenmo:
    def __init__(self):
        self.users = {}

    def create_user(self, name: str, balance: float = 0.0, credit_card_number: str = None) -> User:
        """Create a new user and register them"""
        if name in self.users:
            raise ValueError(f"User with name '{name}' already exists.")
        credit_card = CreditCard(credit_card_number) if credit_card_number else None
        user = User(name=name, balance=balance, credit_card=credit_card)
        self.users[name] = user
        return user

    def get_user(self, name: str) -> User:
        """Retrieve a user by name."""
        return self.users.get(name)

    def render_feed(self, user_name: str = None) -> str:
        """
            Render the feed. If user_name is given, render that user's feed. Otherwise render global feed across all users.
        """
        if user_name:
            if user_name not in self.users:
                raise ValueError(f"User '{user_name}' not found.")
            activities = self.users[user_name].retrieve_activity()
        else:
            seen = set()
            activities = []
            for user in self.users.values():
                for item in user.feed:
                    item_id = id(item)
                    if item_id not in seen:
                        seen.add(item_id)
                        activities.append(item)
        lines = []
        for item in activities:
            if isinstance(item, Payment):
                lines.append(
                    f"{item.sender.name} paid {item.receiver.name} "
                    f"${item.amount:.2f} for {item.note} at {item.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
             )
            elif isinstance(item, tuple) and item[0] == "friend":
                _, user1, user2, timestamp = item
                lines.append(f"{user1.name} and {user2.name} became friends at {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")

        return "\n".join(lines)