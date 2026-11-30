from django.http import HttpResponse

def home(request):
    return HttpResponse("Store is running")

