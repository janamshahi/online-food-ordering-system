from django.urls import path
from . import views

urlpatterns = [

    path("",
        views.menu_list,
        name="menu_list"
    ),

    path("add/",
        views.add_menu,
        name="add_menu"
    ),

    path("edit/<int:pk>/",
        views.menu_edit,
        name="menu_edit"
    ),

    path("delete/<int:pk>/",
        views.menu_delete,
        name="menu_delete"
    ),

    path("categories/",
        views.category_list,
        name="category_list"
    ),

    path("categories/add/",
        views.category_add,
        name="category_add"
    ),
    
    path('category/edit/<int:pk>/', views.category_edit, name='category_edit'),
    path('category/delete/<int:pk>/', views.category_delete, name='category_delete'),
    
        # Customer menu
    path("customer/", views.customer_menu, name="customer_menu"),

]