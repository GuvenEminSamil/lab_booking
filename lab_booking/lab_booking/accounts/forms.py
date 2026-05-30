from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    department = forms.CharField(required=False)
    # Users may self-register as a student or researcher. The Lab Admin role is
    # privileged and can only be granted by an existing admin via /admin/.
    role = forms.ChoiceField(
        choices=[
            (User.Role.STUDENT, 'Student'),
            (User.Role.RESEARCHER, 'Researcher'),
        ],
        initial=User.Role.STUDENT,
    )

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'department', 'role', 'password1', 'password2',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-select' if name == 'role' else 'form-control'
            field.widget.attrs.setdefault('class', css)

    def clean_role(self):
        # Defensive: never let a self-registration grant lab admin privileges.
        role = self.cleaned_data.get('role')
        if role == User.Role.LAB_ADMIN:
            return User.Role.STUDENT
        return role


class LoginForm(AuthenticationForm):
    """AuthenticationForm with Bootstrap styling applied to its widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')