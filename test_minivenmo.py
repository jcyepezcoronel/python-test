"""Unit Tests for MiniVenmo Models."""
import pytest
from models import MiniVenmo, User, CreditCard, Payment

# 1. Create User

class TestCreateUser:
    def test_create_user_basic(self):
        app = MiniVenmo()
        user = app.create_user("Bobby", balance=100.0)
        assert user.name == "Bobby"
        assert user.balance == 100.0
        assert "Bobby" in app.users

    def test_create_user_with_credit_card(self):
        app = MiniVenmo()
        # 4111111111111111111 is a common test card number that passes Luhn's algorithm

        user = app.create_user("Carol", balance=0, credit_card_number="4111111111111111")
        assert user.credit_card is not None
        assert user.credit_card.number == "4111111111111111"

    def test_create_duplicate_user_raises(self):
        app = MiniVenmo()
        app.create_user("Bobby")
        with pytest.raises(ValueError, match="User with name 'Bobby' already exists."):
            app.create_user("Bobby")

    def test_create_user_invalid_card_raises(self):
        app = MiniVenmo()
        with pytest.raises(ValueError, match="Invalid credit card number: 12345"):
            app.create_user("Bobby", credit_card_number="12345")

# 2. User.pay

class TestPay:
    def setup_method(self):
        self.app = MiniVenmo()
        self.bobby = self.app.create_user("Bobby", balance=50.0, credit_card_number="4111111111111111")
        self.carol = self.app.create_user("Carol", balance=20.0)

    def test_pay_from_balance(self):
        """If balance covers it, use balance."""
        self.bobby.pay(self.carol, 30.0, note="Lunch")
        assert self.bobby.balance == 20.0
        assert self.carol.balance == 50.0

    def test_pay_from_credit_card(self):
        """If balance insufficient but credit card available, use credit card."""
        self.bobby.pay(self.carol, 100.0, note="Rent")
        assert self.bobby.balance == 50.0  # Balance should not change
        assert self.carol.balance == 120.0  # Carol should receive the money

    def test_pay_no_balance_no_card_raises(self):
        """If balance insufficient and no credit card, should raise."""
        with pytest.raises(ValueError, match="Carol: Insufficient funds and no credit card available."):
            self.carol.pay(self.bobby, 100.0, note="Dinner")

    def test_pay_negative_amount_raises(self):
        with pytest.raises(ValueError, match="Payment amount must be positive."):
            self.bobby.pay(self.carol, -10.0, note="Invalid payment")

    def test_pay_yourself_raises(self):
        with pytest.raises(ValueError, match="Cannot pay yourself."):
            self.bobby.pay(self.bobby, 10.0, note="Self payment")

    def test_pay_exact_balance(self):
        """Pay exactly the balance amount."""
        self.bobby.pay(self.carol, 50.0, note="Exact")
        assert self.bobby.balance == 0.0
        assert self.carol.balance == 70.0

# 3. Feed / retrieve_activity / render_feed

class TestFeed:
    def setup_method(self):
        self.app = MiniVenmo()
        self.bobby = self.app.create_user("Bobby", balance=100.0)
        self.carol = self.app.create_user("Carol", balance=100.0)

    def test_retrieve_activity_after_payment(self):
        self.bobby.pay(self.carol, 5.0, "Coffee")
        activity = self.bobby.retrieve_activity()
        assert len(activity) == 1
        assert isinstance(activity[0], Payment)

    def test_render_feed_format(self):
        """Feed should match: 'Bobby paid Carol $5.00 for Coffee'."""
        self.bobby.pay(self.carol, 5.0, "Coffee")
        self.carol.pay(self.bobby, 15.0, "Lunch")
        feed = self.app.render_feed("Bobby")
        assert "Bobby paid Carol $5.00 for Coffee" in feed
        assert "Carol paid Bobby $15.00 for Lunch" in feed

    def test_render_user_feed(self):
        self.bobby.pay(self.carol, 5.0, "Coffee")
        self.carol.pay(self.bobby, 15.0, "Lunch")
        feed = self.app.render_feed("Bobby")
        assert "Bobby paid Carol $5.00 for Coffee" in feed
        assert "Carol paid Bobby $15.00 for Lunch" in feed

    def test_receiver_also_sees_payment(self):
        self.bobby.pay(self.carol, 5.0, "Coffee")
        feed_carol = self.app.render_feed("Carol")
        assert "Bobby paid Carol $5.00 for Coffee" in feed_carol

# 4. add_friend + friends in feed

class TestFriends:
    def setup_method(self):
        self.app = MiniVenmo()
        self.bobby = self.app.create_user("Bobby", balance=100.0)
        self.carol = self.app.create_user("Carol", balance=100.0)

    def test_add_friend(self):
        self.bobby.add_friend(self.carol)
        assert self.carol in self.bobby.friends
        assert self.bobby in self.carol.friends

    def test_add_friend_idempotent(self):
        self.bobby.add_friend(self.carol)
        self.bobby.add_friend(self.carol)  # should not duplicate
        assert self.bobby.friends.count(self.carol) == 1

    def test_add_self_raises(self):
        with pytest.raises(ValueError, match="Cannot add yourself as a friend."):
            self.bobby.add_friend(self.bobby)

    def test_friend_shows_in_feed(self):
        """Q5: feed should show friend additions."""
        self.bobby.pay(self.carol, 5.0, "Coffee")
        self.bobby.add_friend(self.carol)
        self.carol.pay(self.bobby, 15.0, "Lunch")

        feed = self.app.render_feed()
        assert "Bobby paid Carol $5.00 for Coffee" in feed
        assert "Bobby and Carol became friends" in feed
        assert "Carol paid Bobby $15.00 for Lunch" in feed

    def test_user_feed_with_friends(self):
        self.bobby.add_friend(self.carol)
        feed = self.app.render_feed("Bobby")
        assert "Bobby and Carol became friends" in feed