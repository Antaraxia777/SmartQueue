# C:\queue_system\pickup\forms.py

from django import forms
from .models import Counter

class CounterForm(forms.ModelForm):
    class Meta:
        model = Counter
        fields = [
            'name', 'staff_name', 'status', 
            'avg_processing_time', 'satisfaction_rate', 
            'abandonment_rate', 'total_processed'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'placeholder': 'Contoh: A'
            }),
            'staff_name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'placeholder': 'Nama petugas counter'
            }),
            'status': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500'
            }),
            'avg_processing_time': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'step': '0.1',
                'placeholder': '0.0'
            }),
            'satisfaction_rate': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'step': '0.1',
                'placeholder': '0.0'
            }),
            'abandonment_rate': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'step': '0.1',
                'placeholder': '0.0'
            }),
            'total_processed': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500',
                'placeholder': '0'
            }),
        }
        labels = {
            'name': 'Nama Counter',
            'staff_name': 'Nama Petugas',
            'status': 'Status',
            'avg_processing_time': 'Rata-rata Waktu Proses (menit)',
            'satisfaction_rate': 'Tingkat Kepuasan (%)',
            'abandonment_rate': 'Tingkat Pembatalan Antrian (%)',
            'total_processed': 'Total Diproses',
        }
        help_texts = {
            'name': 'Contoh: A, B, C, D (unik)',
            'status': 'Active = beroperasi, Inactive = tidak aktif, Offline = offline',
        }

    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name:
            name = name.upper().strip()
        return name