from __future__ import annotations
from typing import List
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator
from django.db.models import ForeignKey


class CustomUser(AbstractUser):
    role = models.ForeignKey('Role', on_delete=models.CASCADE)
    balance = models.IntegerField(validators=[MinValueValidator(0)], default=0)
    avatar = models.ImageField(upload_to='images/avatars/', default='images/avatars/no_avatar.png')
    group = models.ForeignKey('Group', on_delete=models.CASCADE)

    @staticmethod
    def create_user(username: str, first_name: str, last_name: str, role: Role, group: Group, password: str) -> CustomUser:
        user = CustomUser(
            username=username,
            first_name=first_name,
            last_name=last_name,
            role=role,
            balance=0,
            group=group,
        )
        user.set_password(password)
        user.save()
        return user

    def set_new_password(self, password: str):
        self.set_password(password)
        self.save()

    def transfer_money(self, to_user: CustomUser, amount: int) -> bool:
        if amount < 0 or self.balance < amount:
            return False
        self.balance -= amount
        to_user.balance += amount
        self.save()
        to_user.save()
        return True

    @staticmethod
    def search_users(text: str) -> List[CustomUser]:
        return CustomUser.objects.filter(
            models.Q(username__icontains=text) |
            models.Q(first_name__icontains=text) |
            models.Q(last_name__icontains=text)
        ).all()

    @staticmethod
    def get_all_children() -> List[CustomUser]:
        return CustomUser.objects.filter(is_staff=False).all()

    @staticmethod
    def get_user_by_id(id: int) -> CustomUser | None:
        try:
            return CustomUser.objects.get(id=id)
        except CustomUser.DoesNotExist:
            return None

    def prize(self):
        self.balance += self.role.salary * 0.5
        self.save()

    def fine(self):
        self.balance -= self.role.salary * 0.7
        if self.balance < 0:
            self.balance = 0
        self.save()

    def set_new_event(self, event: Event):
        obj = EventParticipant.create_new(self, event)

    def __str__(self):
        return self.username


class Event(models.Model):
    name = models.CharField()
    description = models.TextField()
    prize = models.IntegerField(validators=[MinValueValidator(0)], default=0)

    @staticmethod
    def create_event(name: str, description: str, prize: int) -> Event:
        new_event = Event(name=name, description=description, prize=prize)
        new_event.save()
        return new_event

    @staticmethod
    def get_event_by_id(id: int) -> Event | None:
        try:
            return Event.objects.get(id=id)
        except Event.DoesNotExist:
            return None

    def __str__(self):
        return self.name


class EventParticipant(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Win', 'Win'),
        ('Lose', 'Lose'),
    ]

    event = models.ForeignKey('Event', on_delete=models.CASCADE)
    user = models.ForeignKey('CustomUser', on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')

    @staticmethod
    def get_events_of_user(user: CustomUser) -> List[EventParticipant]:
        return EventParticipant.objects.filter(user=user).all().order_by('-id')

    @staticmethod
    def create_new(user: CustomUser, event: Event) -> EventParticipant:
        new_object = EventParticipant(
            event=event,
            user=user,
        )
        new_object.save()
        return new_object

    def save(
        self,
        *args,
        force_insert=False,
        force_update=False,
        using=None,
        update_fields=None,
    ):
        if self.status == 'Win':
            self.user.balance += self.event.prize
        elif self.status == 'Lose':
            self.user.balance -= self.event.prize
            if self.user.balance < 0:
                self.user.balance = 0
        self.user.save()
        super().save(
            *args,
            force_insert=force_insert,
            force_update=force_update,
            using=using,
            update_fields=update_fields,
        )


class Role(models.Model):
    role = models.CharField()
    salary = models.IntegerField(validators=[MinValueValidator(0)])

    @staticmethod
    def create_role(role: str, salary: int) -> Role:
        new_role = Role(role=role, salary=salary)
        new_role.save()
        return new_role

    @staticmethod
    def get_role_by_id(id: int) -> Role | None:
        try:
            return Role.objects.get(id=id)
        except Role.DoesNotExist:
            return None

    @staticmethod
    def get_role_by_name(name: str) -> Role | None:
        return Role.objects.filter(role=name).first()

    @staticmethod
    def get_start_role_for_children() -> Role:
        return Role.objects.filter(role='Ученик').first()

    def __str__(self):
        return self.role


class Group(models.Model):
    name = models.CharField()
    chat = models.ForeignKey('Chat', on_delete=models.CASCADE)

    @staticmethod
    def create_group(name: str) -> Group:
        chat = Chat.create_chat(title=name)
        new_group = Group(name=name, chat=chat)
        new_group.save()
        return new_group

    @staticmethod
    def get_group_by_name(name: str) -> Group | None:
        return Group.objects.filter(name=name).first()

    @staticmethod
    def get_group_by_id(id: int) -> Group | None:
        try:
            return Group.objects.get(id=id)
        except Group.DoesNotExist:
            return None

    @staticmethod
    def get_teacher_group() -> Group:
        return Group.objects.filter(name='Teachers').first()

    def __str__(self):
        return self.name


class Chat(models.Model):
    title = models.CharField()
    short_title = models.CharField()
    members = models.ManyToManyField('CustomUser', blank=True)

    @staticmethod
    def create_chat(title: str) -> Chat:
        words = title.split()
        if len(words) == 1:
            short_title = words[0][:2].upper()
        else:
            short_title = words[0][0].upper() + words[1][0].upper()
        new_chat = Chat(title=title, short_title=short_title)
        new_chat.save()
        return new_chat

    def __str__(self):
        return self.title


class Message(models.Model):
    author = ForeignKey('CustomUser', on_delete=models.CASCADE)
    text = models.TextField()
    date = models.DateTimeField(auto_now=True)
    chat = models.ForeignKey('Chat', on_delete=models.CASCADE)

    @staticmethod
    def create_message(author: CustomUser, text: str, chat: Chat) -> Message:
        new_message = Message(author=author, text=text, chat=chat)
        new_message.save()
        return new_message
