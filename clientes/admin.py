from django.contrib import admin
from .models import Cliente, PagamentoFiado


class PagamentoInline(admin.TabularInline):
    model = PagamentoFiado
    extra = 0


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nome", "telefone", "limite_credito", "saldo_devedor"]
    search_fields = ["nome"]
    inlines = [PagamentoInline]
