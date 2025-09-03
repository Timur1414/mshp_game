from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import Http404, JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.views.generic import TemplateView, DetailView, ListView
from main.forms import AddUsersForm, ProfileEditForm, ChoiceEventForm
from main.models import CustomUser, Role, Group, Event, EventParticipant
from main.validators import validate_file_extension
import csv
from charset_normalizer import detect


class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        raise Http404()


def logout_view(request):
    logout(request)
    return redirect('index')


class IndexPage(TemplateView):
    template_name = 'pages/index/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Index'
        return context


class ClosedRegistrationPage(TemplateView):
    template_name = 'registration/registration_closed.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Registration'
        return context


class ProfilePage(LoginRequiredMixin, DetailView):
    template_name = 'pages/profile/index.html'
    context_object_name = 'user'
    model = CustomUser
    pk_url_kwarg = 'id'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['same_user'] = self.request.user == self.get_object()
        context['title'] = self.get_object().username
        context['events'] = EventParticipant.get_events_of_user(self.get_object())
        return context

    def post(self, request, *args, **kwargs):
        value = int(request.POST.get('value'))
        success = request.user.transfer_money(self.get_object(), value)
        return redirect('profile', id=self.get_object().id)


class ProfileEditPage(LoginRequiredMixin, TemplateView):
    template_name = 'pages/profile/edit.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit profile'
        return context

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        initial = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
            'avatar': request.user.avatar,
        }
        context['form'] = ProfileEditForm(initial=initial)
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        user = request.user
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        user.save()
        return redirect('profile', id=user.id)


class FinancePage(LoginRequiredMixin, ListView):
    template_name = 'pages/finance/index.html'
    model = CustomUser
    context_object_name = 'users'

    def get_queryset(self):
        return CustomUser.get_all_children()

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Finance'
        return context


@login_required()
def prize_page(request, id: int):
    if not request.user.is_staff:
        raise Http404()
    user = CustomUser.get_user_by_id(id)
    if user is None:
        raise Http404()
    user.prize()
    return redirect('finance')


@login_required()
def fine_page(request, id: int):
    if not request.user.is_staff:
        raise Http404()
    user = CustomUser.get_user_by_id(id)
    if user is None:
        raise Http404()
    user.fine()
    return redirect('finance')


@login_required()
def add_money_page(request):
    if not request.user.is_staff:
        raise Http404()
    if request.method == 'POST':
        user_id = int(request.POST.get('user_id'))
        value = int(request.POST.get('value'))
        try:
            user = CustomUser.get_user_by_id(user_id)
            if user is None or value < 0:
                raise ValueError()
            user.balance += value
            user.save()
        except (ValueError, TypeError):
            return redirect('finance')
    return redirect('finance')


class AddUsersPage(StaffRequiredMixin, TemplateView):
    template_name = 'pages/profile/add_users.html'

    def get(self, request, *args, **kwargs):
        context = {
            'title': 'add users',
            'form': AddUsersForm(),
        }
        return render(request, 'pages/profile/add_users.html', context)

    def post(self, request, *args, **kwargs):
        uploaded_file = request.FILES.get('file')
        validate_file_extension(uploaded_file, allowed_extensions=['csv', 'xml', 'xlsx'])
        raw_data = uploaded_file.read()
        detected_encoding = detect(raw_data)['encoding']
        decoded_file = raw_data.decode(detected_encoding)
        reader = list(csv.reader(decoded_file.splitlines()))
        role_id = int(request.POST.get('role'))
        role = Role.get_role_by_id(role_id)
        group_id = int(request.POST.get('group'))
        group = Group.get_group_by_id(group_id)
        for row in reader:
            row = row[0].lower().split(';')
            CustomUser.create_user(
                username=row[0],
                first_name=row[2].split()[0],
                last_name=row[2].split()[1],
                role=role,
                group=group,
                password=row[1],
            )
            break
        return redirect('admin:index')


def search_users(request):
    cards = {
        'finance': 'pages/finance/usercard.html',
        'set_password': 'pages/profile/usercard.html',
        'events': 'pages/events/usercard.html',
    }
    value = request.GET.get('value', '')
    type = request.GET.get('type')
    if value:
        users = CustomUser.search_users(value)
    else:
        users = CustomUser.get_all_children()
    if users:
        html_code = ''.join(render_to_string(cards[type], {'user': user}, request) for user in users)
    else:
        html_code = '<p>No users.</p>'
    return JsonResponse({
        'html': html_code,
    })


class SetPasswordPage(StaffRequiredMixin, TemplateView):
    template_name = 'pages/profile/set_password.html'

    def get(self, request, *args, **kwargs):
        context = {
            'title': 'set password',
            'users': CustomUser.get_all_children(),
        }
        return render(request, 'pages/profile/set_password.html', context)

    def post(self, request, *args, **kwargs):
        user_id = int(request.POST.get('user_id'))
        new_password = request.POST.get('new_password')
        try:
            user = CustomUser.get_user_by_id(user_id)
            if user is None or not new_password:
                raise ValueError()
            user.set_new_password(new_password)
        except (ValueError, TypeError):
            return redirect('set_password')
        return redirect('set_password')


class EventsPage(StaffRequiredMixin, TemplateView):
    template_name = 'pages/events/index.html'

    def get(self, request, *args, **kwargs):
        context = {
            'title': 'Events',
            'users': CustomUser.get_all_children(),
            'form': ChoiceEventForm(),
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        user_id = int(request.POST.get('user_id'))
        user = CustomUser.get_user_by_id(user_id)
        event_id = int(request.POST.get('event'))
        event = Event.get_event_by_id(event_id)
        if not user or not event:
            raise Http404()
        user.set_new_event(event)
        return redirect('events')
