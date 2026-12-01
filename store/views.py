from django.http import HttpResponse
from .cart import Cart
from .models import Product

def home(request):
    return HttpResponse("Store is running")
