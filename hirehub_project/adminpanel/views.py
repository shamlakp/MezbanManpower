import json
import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.db.utils import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from moderator.forms import JobPostForm, CompanyProfileForm
from moderator.models import JobPost, CompanyProfile, ApplicantProfile, JobApplication

from .decorators import admin_required
from .models import CustomUser, PlatformSettings, OTPVerification, AdminNotification
from .serializers import CustomUserSerializer, PlatformSettingsSerializer

logger = logging.getLogger(__name__)

@login_required
@admin_required
def admin_dashboard(request):
    jobs = JobPost.objects.all().order_by('-id')
    recruiters = CustomUser.objects.filter(user_type='recruiter')
    unread_notifications = AdminNotification.objects.filter(is_read=False)
    return render(request, 'adminpanel/dashboard.html', {
        'jobs': jobs,
        'recruiters': recruiters,
        'notifications': unread_notifications,
    })

@login_required
@admin_required
def approve_job(request, job_id):
    job = get_object_or_404(JobPost, id=job_id)
    job.is_approved = True
    job.save()
    return redirect('adminpanel:admin_dashboard')


@login_required
@admin_required
def deactivate_job(request, job_id):
    job = get_object_or_404(JobPost, id=job_id)
    job.is_approved = False
    job.save()
    return redirect('adminpanel:admin_dashboard') 

@login_required
@admin_required
def mark_notification_read(request, notif_id):
    if request.method == 'POST':
        notif = get_object_or_404(AdminNotification, id=notif_id)
        notif.is_read = True
        notif.save()
    return redirect('adminpanel:admin_dashboard')

@login_required
def add_company(request):
    if request.user.user_type != 'admin':
        return redirect('adminpanel:admin_dashboard')

    form = CompanyProfileForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('adminpanel:manage_companies')

    return render(request, 'adminpanel/add_company.html', {'form': form})


@login_required
def manage_companies(request):
    if request.user.user_type != 'admin':
        return redirect('adminpanel:admin_dashboard')

    companies = CompanyProfile.objects.select_related('user').order_by('company_name')
    return render(request, 'adminpanel/manage_companies.html', {'companies': companies})



@login_required
def manage_jobs(request):
    if request.user.user_type != 'admin':
        return redirect('adminpanel:admin_dashboard')

    jobs = JobPost.objects.select_related('company').order_by('-created_at')
    return render(request, 'adminpanel/manage_jobs.html', {'jobs': jobs})



@csrf_exempt
@login_required
def ajax_edit_company(request, company_id):
    data = json.loads(request.body)
    company = get_object_or_404(CompanyProfile, id=company_id)
    form = CompanyProfileForm(data, instance=company)
    if form.is_valid():
        form.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'errors': form.errors})


@csrf_exempt
@login_required
def ajax_delete_company(request, company_id):
    try:
        company = get_object_or_404(CompanyProfile, id=company_id)
        company.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@csrf_exempt
@login_required
@admin_required
def ajax_delete_user(request, user_id):
    redirect_url = '/admin/adminpanel/customuser/'
    
    if request.method in ['POST', 'GET']:
        try:
            with transaction.atomic():
                target_user = get_object_or_404(CustomUser, id=user_id)
                
                if target_user == request.user:
                    error_msg = 'You cannot delete yourself.'
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({'success': False, 'error': error_msg})
                    return redirect(redirect_url)

                # Explicitly handle related objects if needed, although CASCADE should work
                # Deleting the user will trigger CASCADE on CompanyProfile and ApplicantProfile
                target_user.delete()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': True})
                return redirect(redirect_url)
                
        except ProtectedError as e:
            error_msg = f"Cannot delete user: {str(e)}"
            logger.error(f"ProtectedError deleting user {user_id}: {e}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg})
            return redirect(redirect_url)
        except IntegrityError as e:
            error_msg = f"Database integrity error: {str(e)}"
            logger.error(f"IntegrityError deleting user {user_id}: {e}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg})
            return redirect(redirect_url)
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(f"Error deleting user {user_id}: {e}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg})
            return redirect(redirect_url)
            
    return JsonResponse({'success': False, 'error': 'Invalid request method.'})



@csrf_exempt
@login_required
def ajax_edit_job(request, job_id):
    job = get_object_or_404(JobPost, id=job_id)
    if request.method == 'POST' and request.user.user_type == 'admin':
        form = JobPostForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    return JsonResponse({'success': False, 'error': 'Invalid request'})



@csrf_exempt
@login_required
def ajax_delete_job(request, job_id):
    if request.method == 'POST' and request.user.user_type == 'admin':
        try:
            job = JobPost.objects.get(id=job_id)
            job.delete()
            return JsonResponse({'success': True})
        except JobPost.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Job not found'})
    return JsonResponse({'success': False, 'error': 'Invalid request'})


from rest_framework.throttling import AnonRateThrottle


class OTPRateThrottle(AnonRateThrottle):
    scope = 'otp'


class LoginAPI(APIView):
    def post(self, request):
        mobile_number = request.data.get('mobile_number') or request.data.get('username')
        password = request.data.get('password')
        
        # Allow login with either mobile number or username
        user_check = CustomUser.objects.filter(mobile_number=mobile_number).first() or CustomUser.objects.filter(username=mobile_number).first()
        
        if user_check and user_check.check_password(password):
            user = user_check
            if not user.is_active:
                return Response({'error': 'Please verify your mobile number before logging in.'}, status=status.HTTP_401_UNAUTHORIZED)
                
            token, created = Token.objects.get_or_create(user=user)
            from moderator.utils import notify_admin_on_login
            notify_admin_on_login(user)
            return Response({'status': 'success', 'user_type': user.user_type, 'username': user.username, 'token': token.key})
            
        return Response({'error': 'Invalid Credentials'}, status=status.HTTP_400_BAD_REQUEST)

class SendOTPAPI(APIView):
    """Registration OTP. The code is only returned in the response when
    OTP_RETURN_IN_RESPONSE is on (local dev / demo without an SMS provider)."""
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]

    def post(self, request):
        mobile_number = request.data.get('mobile_number')
        if not mobile_number:
            return Response({'error': 'Mobile number is required.'}, status=status.HTTP_400_BAD_REQUEST)

        # Check if mobile_number is already registered
        if CustomUser.objects.filter(mobile_number=mobile_number).exists() or CustomUser.objects.filter(username=mobile_number).exists():
            return Response({'error': 'Mobile number is already registered.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            otp_obj, _ = OTPVerification.objects.get_or_create(mobile_number=mobile_number)
            otp_obj.generate_otp()

            if getattr(settings, 'OTP_RETURN_IN_RESPONSE', False):
                logger.info("Registration OTP generated for %s (returned in response)", mobile_number)
                return Response({
                    'message': 'OTP generated (demo mode, no SMS provider).',
                    'otp': otp_obj.otp,
                    'is_test': True,
                }, status=status.HTTP_200_OK)

            # TODO: send otp_obj.otp through an SMS provider here.
            return Response({'message': 'OTP sent.'}, status=status.HTTP_200_OK)

        except Exception:
            logger.exception("Error in SendOTPAPI")
            return Response({'error': 'Server error. Please try again later.'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class VerifyOTPAPI(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]

    def post(self, request):
        try:
            mobile_number = request.data.get('mobile_number')
            otp = str(request.data.get('otp') or '')

            if not mobile_number or not otp:
                return Response({'error': 'Mobile number and OTP are required.'}, status=status.HTTP_400_BAD_REQUEST)

            otp_obj = OTPVerification.objects.filter(mobile_number=mobile_number).first()
            if not otp_obj:
                return Response({'error': 'No OTP found for this mobile number.'}, status=status.HTTP_400_BAD_REQUEST)

            if not otp_obj.check_otp(otp):
                return Response({'error': 'Invalid or expired OTP.'}, status=status.HTTP_400_BAD_REQUEST)

            otp_obj.is_verified = True
            otp_obj.save(update_fields=['is_verified'])
            return Response({'message': 'Mobile number verified successfully.'}, status=status.HTTP_200_OK)
        except Exception:
            logger.exception("Error in VerifyOTPAPI")
            return Response({'error': 'Verification failed due to a server error.'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class RegisterAPI(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        mobile_number = request.data.get('mobile_number')
        if mobile_number:
            otp_obj = OTPVerification.objects.filter(mobile_number=mobile_number).first()
            if not otp_obj or not otp_obj.is_verified:
                return Response({"error": "Please verify your mobile number with an OTP first."}, status=status.HTTP_400_BAD_REQUEST)

        # We use a dedicated recruiter serializer to ensure password hashing and correct user_type
        from .serializers import RecruiterRegisterSerializer
        serializer = RecruiterRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            user.is_active = True # Auto-activate for testing
            user.save()
            # Clean up the OTP entry
            if mobile_number and otp_obj:
                otp_obj.delete()
            return Response({"message": "Registration successful. You can log in immediately."}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PlatformSettingsAPI(APIView):
    def get(self, request):
        p_settings = PlatformSettings.objects.first()
        if not p_settings:
            # Create default settings if none exist
            p_settings = PlatformSettings.objects.create()
        serializer = PlatformSettingsSerializer(p_settings)
        return Response(serializer.data)

class MeAPI(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'user_type': user.user_type,
            'is_active': user.is_active,
            'domain': settings.DOMAIN if hasattr(settings, 'DOMAIN') else 'http://127.0.0.1:8000'
        }
        
        # Lazy create profile if missing and include in response
        if user.user_type == 'applicant':
            profile, created = ApplicantProfile.objects.get_or_create(user=user)
            from moderator.serializers import ApplicantProfileSerializer
            data['profile'] = ApplicantProfileSerializer(profile, context={'request': request}).data
        elif user.user_type == 'recruiter':
            profile = CompanyProfile.objects.filter(user=user).first()
            if not profile:
                profile = CompanyProfile.objects.create(
                    user=user,
                    company_name=f"{user.username} Company"
                )
            from moderator.serializers import CompanyProfileSerializer
            data['profile'] = CompanyProfileSerializer(profile, context={'request': request}).data
        
        return Response(data, status=status.HTTP_200_OK)

class ForgotPasswordSendOTPAPI(APIView):
    """Password-reset OTP. It is NEVER returned in the response: it is emailed
    to the address on the account. The reply is identical whether or not the
    account exists, so numbers cannot be probed."""
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]

    GENERIC_REPLY = {'message': 'If an account with this number exists and has an email address, a reset code has been sent to it.'}

    def post(self, request):
        mobile_number = request.data.get('mobile_number')
        if not mobile_number:
            return Response({'error': 'Mobile number is required.'}, status=status.HTTP_400_BAD_REQUEST)

        user = (CustomUser.objects.filter(mobile_number=mobile_number).first()
                or CustomUser.objects.filter(username=mobile_number).first())
        if not user or not user.email:
            return Response(self.GENERIC_REPLY, status=status.HTTP_200_OK)

        try:
            otp_obj, _ = OTPVerification.objects.get_or_create(mobile_number=mobile_number)
            otp_obj.generate_otp()
            send_mail(
                subject='Mezban Manpower password reset code',
                message=f'Your password reset code is {otp_obj.otp}. It is valid for 10 minutes. '
                        'If you did not request this, ignore this email.',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Error in ForgotPasswordSendOTPAPI")
        return Response(self.GENERIC_REPLY, status=status.HTTP_200_OK)

class ResetPasswordAPI(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPRateThrottle]

    def post(self, request):
        try:
            mobile_number = request.data.get('mobile_number')
            otp = str(request.data.get('otp') or '')
            new_password = request.data.get('new_password')

            if not all([mobile_number, otp, new_password]):
                return Response({'error': 'Mobile number, OTP, and new password are required.'}, status=status.HTTP_400_BAD_REQUEST)

            otp_obj = OTPVerification.objects.filter(mobile_number=mobile_number).first()
            if not otp_obj or not otp_obj.check_otp(otp):
                return Response({'error': 'Invalid or expired OTP.'}, status=status.HTTP_400_BAD_REQUEST)

            user = (CustomUser.objects.filter(mobile_number=mobile_number).first()
                    or CustomUser.objects.filter(username=mobile_number).first())
            if not user:
                return Response({'error': 'Invalid or expired OTP.'}, status=status.HTTP_400_BAD_REQUEST)

            from django.contrib.auth.password_validation import validate_password
            from django.core.exceptions import ValidationError
            try:
                validate_password(new_password, user)
            except ValidationError as e:
                return Response({'error': ' '.join(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

            user.set_password(new_password)
            user.save()
            Token.objects.filter(user=user).delete()  # log out old sessions
            otp_obj.delete()
            return Response({'message': 'Password reset successfully.'}, status=status.HTTP_200_OK)
        except Exception:
            logger.exception("Error in ResetPasswordAPI")
            return Response({'error': 'Password reset failed due to a server error.'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)