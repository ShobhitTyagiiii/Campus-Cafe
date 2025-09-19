from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import FoodItem,Category
from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['reviewer_name', 'rating', 'comment']
        widgets = {
            'reviewer_name': forms.TextInput(attrs={'placeholder': 'Your Name'}),
            'rating': forms.NumberInput(attrs={'min': 1, 'max': 5, 'placeholder': 'Rating (1-5)'}),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write your review...'}),
        }

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'shadow-sm appearance-none border rounded-lg w-full py-3 px-4 text-gray-700 leading-tight focus:outline-none focus:ring-2 focus:ring-red-500',
                'placeholder': 'e.g., Snacks'
            })
        }

class FoodItemForm(forms.ModelForm):
    class Meta:
        model = FoodItem
        fields = ['name', 'description', 'price', 'image', 'quantity','category']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'shadow appearance-none border rounded w-full py-2 px-3 text-gray-700'}),
            'description': forms.Textarea(attrs={'class': 'shadow appearance-none border rounded w-full py-2 px-3 text-gray-700', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'shadow appearance-none border rounded w-full py-2 px-3 text-gray-700'}),
            'quantity': forms.NumberInput(attrs={'class': 'shadow appearance-none border rounded w-full py-2 px-3 text-gray-700'}),
            'image': forms.FileInput(attrs={'class': 'block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-orange-50 file:text-orange-700 hover:file:bg-orange-100'}),
            'category': forms.Select(attrs={'class': 'shadow-sm appearance-none border rounded-lg w-full py-3 px-4 text-gray-700 leading-tight focus:outline-none focus:ring-2 focus:ring-red-500'}),
        }
        

class CustomUserCreationForm(UserCreationForm):
    # --- Fields must be defined here, at the class level ---
    security_key = forms.CharField(
        max_length=50, 
        help_text="Enter the secret key to create an account.",
        widget=forms.PasswordInput # Use PasswordInput to hide the key as it's typed
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # --- Styling logic stays inside the __init__ method ---
        tailwind_classes = 'shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:shadow-outline'
        
        # Add the classes to each field's widget
        self.fields['username'].widget.attrs.update({'class': tailwind_classes})
        self.fields['first_name'].widget.attrs.update({'class': tailwind_classes})
        self.fields['last_name'].widget.attrs.update({'class': tailwind_classes})
        self.fields['password1'].widget.attrs.update({'class': tailwind_classes})
        self.fields['password2'].widget.attrs.update({'class': tailwind_classes})
        self.fields['security_key'].widget.attrs.update({'class': tailwind_classes})

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name')