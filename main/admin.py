from django.contrib import admin
from main.models import CustomUser, Role, Group, Chat, Message, Event, EventParticipant


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'first_name', 'last_name', 'role', 'group')
    list_display_links = ('id', 'username', 'first_name', 'last_name', 'role', 'group')
    list_filter = ('is_active', 'group', 'role')
    search_fields = ('username', 'first_name', 'last_name', 'role__role', 'group__name')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('name', 'prize')
    list_display_links = ('name',)
    search_fields = ('name', 'description',)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('role', 'salary')
    list_display_links = ('role',)
    ordering = ('salary',)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name',)
    list_display_links = ('name',)
    ordering = ('name',)
    search_fields = ('name',)


@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('short_title', 'title')
    list_display_links = ('short_title', 'title')
    search_fields = ('short_title', 'title')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('chat',)
    list_display_links = ('chat',)
    search_fields = ('chat__title', 'chat__short_title', 'text')
    list_filter = ('author',)


@admin.register(EventParticipant)
class EventParticipantAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'event', 'status')
    list_display_links = ('id', 'user', 'event', 'status')
    list_filter = ('status', 'user', 'event')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'event__name')
