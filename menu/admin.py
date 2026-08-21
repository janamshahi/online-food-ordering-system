from django.contrib import admin
from .models import Menu,Category
# Register your models here.
# admin.site.register(Menu)
@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display=(
        'dish_name',
        'dish_price',
        'category',
        'restaurant',
        
    )
admin.site.register(Category)