# parts/views.py

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Part, Category


@login_required
def parts_list(request):
    parts      = Part.objects.select_related('category', 'compatible_vehicle').all()
    categories = Category.objects.all()

    search      = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '')

    if search:
        parts = parts.filter(name__icontains=search) | \
                Part.objects.filter(part_id__icontains=search)
    if category_id:
        parts = parts.filter(category_id=category_id)

    return render(request, 'parts/list.html', {
        'parts':             parts,
        'categories':        categories,
        'search':            search,
        'selected_category': category_id,
    })


@login_required
def part_detail(request, part_id):
    part = get_object_or_404(Part, part_id=part_id)
    return render(request, 'parts/detail.html', {'part': part})


@login_required
def ajax_part_search(request):
    """AJAX: Returns up to 10 matching parts as JSON for live search."""
    q = request.GET.get('q', '').strip()
    if not q or len(q) < 2:
        return JsonResponse({'results': []})

    parts = Part.objects.filter(
        name__icontains=q
    ).select_related('category')[:10]

    results = [{
        'part_id':  p.part_id,
        'name':     p.name,
        'category': p.category.name if p.category else '—',
        'price':    str(p.price),
    } for p in parts]

    return JsonResponse({'results': results})