from rest_framework import serializers
from .models import Incident, IncidentNote


class IncidentNoteSerializer(serializers.ModelSerializer):
    author_email = serializers.SerializerMethodField()

    class Meta:
        model = IncidentNote
        fields = ['id', 'content', 'author_email', 'created_at']

    def get_author_email(self, obj):
        return obj.author.email if obj.author else None


class IncidentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incident
        fields = ['id', 'title', 'severity', 'status', 'assigned_to', 'created_at', 'resolved_at']


class IncidentDetailSerializer(serializers.ModelSerializer):
    notes = IncidentNoteSerializer(many=True, read_only=True)

    class Meta:
        model = Incident
        fields = '__all__'
