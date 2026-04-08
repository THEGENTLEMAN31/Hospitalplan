from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, CreateView, UpdateView, DetailView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta, date
from django.db.models import Prefetch
from .models import Staff, Service, Shift, Absence, ShiftAssignment, CareUnit
from .forms import StaffForm, AbsenceForm, ShiftAssignmentForm

def dashboard(request):
    context = {
        'total_staff': Staff.objects.count(),
        'active_staff': Staff.objects.filter(is_active=True).count(),
        'total_services': Service.objects.count(),
        'total_shifts': Shift.objects.filter(start_datetime__date=timezone.now().date()).count(),
        'active_absences': Absence.objects.filter(expected_end_date__gte=timezone.now().date(), start_date__lte=timezone.now().date()).count(),
    }
    return render(request, 'hospital/dashboard.html', context)

# --- STAFF VIEWS ---
class StaffListView(ListView):
    model = Staff
    template_name = 'hospital/staff_list.html'
    context_object_name = 'staff_members'
    ordering = ['last_name']

class StaffCreateView(CreateView):
    model = Staff
    form_class = StaffForm
    template_name = 'hospital/staff_form.html'
    success_url = reverse_lazy('staff_list')
    
    def form_valid(self, form):
        messages.success(self.request, "Soignant ajouté avec succès.")
        return super().form_valid(form)

class StaffUpdateView(UpdateView):
    model = Staff
    form_class = StaffForm
    template_name = 'hospital/staff_form.html'
    success_url = reverse_lazy('staff_list')

    def form_valid(self, form):
        messages.success(self.request, "Profil mis à jour.")
        return super().form_valid(form)

# --- ABSENCE VIEWS ---
class AbsenceListView(ListView):
    model = Absence
    template_name = 'hospital/absence_list.html'
    context_object_name = 'absences'
    ordering = ['-start_date']

class AbsenceCreateView(CreateView):
    model = Absence
    form_class = AbsenceForm
    template_name = 'hospital/absence_form.html'
    success_url = reverse_lazy('absence_list')

    def form_valid(self, form):
        messages.success(self.request, "Absence enregistrée.")
        return super().form_valid(form)

# --- PLANNING GRID VIEW ---
class PlanningGridView(TemplateView):
    template_name = 'hospital/planning_grid.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # On affiche les 7 prochains jours
        start_date = date.today()
        days = [start_date + timedelta(days=i) for i in range(7)]
        
        units = CareUnit.objects.prefetch_related(
            Prefetch('shifts', queryset=Shift.objects.filter(start_datetime__date__in=days).prefetch_related('assignments__staff'))
        ).all()

        context['days'] = days
        context['units'] = units
        return context

# --- SERVICES ---
def service_list(request):
    services = Service.objects.all().order_by('name')
    return render(request, 'hospital/service_list.html', {'services': services})

# --- ASSIGNMENT ACTIONS ---
def assign_staff(request, shift_id):
    shift = get_object_or_404(Shift, pk=shift_id)
    if request.method == 'POST':
        form = ShiftAssignmentForm(request.POST, shift=shift)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Affectation réussie.")
                return redirect('planning_grid')
            except Exception as e:
                messages.error(request, f"Erreur : {str(e)}")
    else:
        form = ShiftAssignmentForm(shift=shift)
    
    return render(request, 'hospital/assign_form.html', {'form': form, 'shift': shift})

def remove_assignment(request, assignment_id):
    assignment = get_object_or_404(ShiftAssignment, pk=assignment_id)
    try:
        assignment.delete()
        messages.success(request, "Affectation supprimée.")
    except Exception as e:
        messages.error(request, str(e))
    return redirect('planning_grid')
