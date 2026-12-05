from rest_framework import serializers


class ContactLinkDTO(serializers.Serializer):
    label = serializers.CharField()
    url = serializers.CharField()


class ContactDTO(serializers.Serializer):
    name = serializers.CharField()
    title = serializers.CharField()
    message_intro = serializers.CharField()
    resume_url = serializers.CharField()
    email = serializers.CharField()
    phone = serializers.CharField()
    links = ContactLinkDTO(many=True)


class ShortReferralMessageDTO(serializers.Serializer):
    max_length = serializers.IntegerField()
    lines = serializers.ListField(child=serializers.CharField())


class LongReferralMessageDTO(serializers.Serializer):
    company_fallback = serializers.CharField()
    lines = serializers.ListField(child=serializers.CharField())


class EmailMessageDTO(serializers.Serializer):
    subject_single = serializers.CharField()
    subject_multiple = serializers.CharField()
    apply_sentence_single = serializers.CharField()
    apply_sentence_multiple = serializers.CharField()
    lines = serializers.ListField(child=serializers.CharField())


class MessagesDTO(serializers.Serializer):
    short_referral = ShortReferralMessageDTO()
    long_referral = LongReferralMessageDTO()
    email = EmailMessageDTO()


class AppConfigResponseDTO(serializers.Serializer):
    contact = ContactDTO()
    skills_summary = serializers.CharField()
    messages = MessagesDTO()
