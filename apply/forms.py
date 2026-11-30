from django import forms
from django.contrib.auth.models import User
from .models import Producto, Perfil

class RegistroUsuarioForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    direccion = forms.CharField(max_length=200, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    codigo_postal = forms.CharField(max_length=10, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    telefono = forms.CharField(max_length=15, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'password']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
            'email': forms.EmailInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
        }
        
class ActualizarPerfilForm(forms.ModelForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    direccion = forms.CharField(max_length=200, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    codigo_postal = forms.CharField(max_length=10, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))
    telefono = forms.CharField(max_length=15, widget=forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}))

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
        }
        
class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'marca', 'precio', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
            'marca': forms.TextInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
            'precio': forms.NumberInput(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full'}),
            'descripcion': forms.Textarea(attrs={'class': 'bg-slate-900 border border-slate-700 text-white p-2 rounded-xl w-full', 'rows': 3}),
        }