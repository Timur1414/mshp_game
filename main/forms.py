from django import forms
from main.models import Group, Role, CustomUser, Event


class AddUsersForm(forms.Form):
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        empty_label='Выберите группу',
        label='Группа',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    role = forms.ModelChoiceField(
        queryset=Role.objects.all(),
        empty_label='Выберите роль',
        label='Роль',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    file = forms.FileField(
        label='Выберите CSV файл',
        widget=forms.FileInput(attrs={'class': 'form-control'}),
    )


class ProfileEditForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'avatar']


class ChoiceEventForm(forms.Form):
    event = forms.ModelChoiceField(
        queryset=Event.objects.all(),
        empty_label='Выберите событие',
        label='Событие',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
