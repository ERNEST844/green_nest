from django.db import models

UGANDA_MONTHS = [(i, m) for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], 1)]

UGANDA_REGIONS_GUIDE = [
    ('central', 'Central (Kampala area, L. Victoria basin)'),
    ('eastern', 'Eastern (Mt. Elgon, Mbale area)'),
    ('northern', 'Northern (Gulu, dry season)'),
    ('western', 'Western (Rwenzori highlands, Mbarara)'),
    ('all', 'All Uganda'),
]

class CareGuide(models.Model):
    title = models.CharField(max_length=200)
    category = models.ForeignKey('catalog.Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='care_guides')
    product = models.ForeignKey('catalog.Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='care_guides')
    light_needs = models.CharField(max_length=100, blank=True, help_text='e.g. Full sun, Partial shade')
    water_frequency = models.CharField(max_length=100, blank=True, help_text='e.g. Water daily in dry season')
    soil_type = models.CharField(max_length=200, blank=True)
    growth_notes = models.TextField(blank=True)
    body = models.TextField(help_text='Full care guide in markdown or plain text')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self): return self.title

class PlantingCalendar(models.Model):
    region = models.CharField(max_length=20, choices=UGANDA_REGIONS_GUIDE)
    month = models.IntegerField(choices=UGANDA_MONTHS)
    category = models.ForeignKey('catalog.Category', on_delete=models.SET_NULL, null=True, related_name='calendar_entries')
    recommendation = models.TextField(help_text='What to plant, what to avoid this month in this region')
    
    class Meta:
        unique_together = ('region', 'month', 'category')
