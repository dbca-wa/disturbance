import traceback
import base64
import geojson
from six.moves.urllib.parse import urlparse
from wsgiref.util import FileWrapper
from django.db.models import Q, Min
from django.db import transaction
from django.http import HttpResponse
from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.conf import settings
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from rest_framework import viewsets, serializers, status, generics, views, mixins
from rest_framework.decorators import action, renderer_classes
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser, BasePermission
from rest_framework.pagination import PageNumberPagination
from rest_framework_datatables.pagination import DatatablesPageNumberPagination
from datetime import datetime, timedelta
from collections import OrderedDict
from django.core.cache import cache
from ledger.accounts.models import EmailUser,OrganisationAddress
from ledger.address.models import Country
from datetime import datetime,timedelta, date
from disturbance.helpers import is_customer, is_internal
from disturbance.components.organisations.models import  (   
                                    Organisation,
                                    OrganisationContact,
                                    OrganisationRequest,
                                    OrganisationRequestUserAction,
                                    OrganisationContact,
                                    OrganisationAccessGroup,
                                    OrganisationRequestLogEntry,
                                    OrganisationAction,
                                    ledger_organisation,
                                )

from disturbance.components.organisations.serializers import (   
                                        OrganisationSerializer,
                                        OrganisationAddressSerializer,
                                        DetailsSerializer,
                                        OrganisationRequestSerializer,
                                        OrganisationContactSerializer,
                                        OrganisationRequestDTSerializer,
                                        OrganisationContactSerializer,
                                        OrganisationCheckSerializer,
                                        OrganisationPinCheckSerializer,
                                        OrganisationRequestActionSerializer,
                                        OrganisationActionSerializer,
                                        OrganisationRequestCommsSerializer,
                                        OrganisationCommsSerializer,
                                        OrganisationUnlinkUserSerializer,
                                        OrgUserAcceptSerializer,
                                        MyOrganisationsSerializer,
                                        OrganisationCheckExistSerializer,
                                        LedgerOrganisationFilterSerializer,
                                        OrganisationLogEntrySerializer,
                                    )
from disturbance.components.proposals.serializers import (
                                        DTProposalSerializer,
                                    )
from disturbance.components.organisations.emails import (
                        send_organisation_address_updated_email_notification,
                        send_organisation_id_upload_email_notification,
                        send_organisation_request_email_notification,
                    )
from disturbance.components.organisations.permissions import (
    InternalOrganisationPermission,
    OrganisationRequestAssessorPermission,
)
from disturbance.components.main.utils import get_template_group, handle_validation_error


class OrganisationViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin, mixins.ListModelMixin):
    queryset = Organisation.objects.none()
    serializer_class = OrganisationSerializer
    allow_external = False #TODO: review this - workaround for allowing organisations to be accessed when validating pins

    def get_queryset(self):
        user = self.request.user
        if is_internal(self.request) or self.allow_external:
            return Organisation.objects.all()
        elif is_customer(self.request):
            return user.disturbance_organisations.all()
        return Organisation.objects.none()

    @action(methods=['GET',], detail=True)
    def contacts(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            instance.update_contacts(request)
            
            # Get all contacts excluding pending
            queryset = instance.contacts.exclude(user_status='pending')
            
            # DataTables parameters
            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')
            
            # Total records before filtering
            records_total = queryset.count()
            
            # Apply search filter if provided
            if search_value:
                queryset = queryset.filter(
                    Q(first_name__icontains=search_value) |
                    Q(last_name__icontains=search_value) |
                    Q(email__icontains=search_value) |
                    Q(phone_number__icontains=search_value) |
                    Q(mobile_number__icontains=search_value) |
                    Q(fax_number__icontains=search_value)
                )
            
            # Total records after filtering
            records_filtered = queryset.count()
            
            # Apply ordering
            order_column_index = request.GET.get('order[0][column]', 0)
            order_dir = request.GET.get('order[0][dir]', 'asc')
            
            # Map column indices to field names
            order_columns = ['first_name', 'phone_number', 'mobile_number', 'fax_number', 'email']
            if order_column_index and int(order_column_index) < len(order_columns):
                order_field = order_columns[int(order_column_index)]
                if order_dir == 'desc':
                    order_field = f'-{order_field}'
                queryset = queryset.order_by(order_field)
            
            # Apply pagination
            queryset = queryset[start:start + length]
            
            serializer = OrganisationContactSerializer(queryset, many=True)
            
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data
            })
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True)
    def contacts_linked(self, request, *args, **kwargs):
        try:
            qs = self.get_queryset()
            serializer = OrganisationContactSerializer(qs,many=True)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True)
    def contacts_exclude(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            qs = instance.contacts.exclude(user_status='draft')
            
            # DataTables parameters
            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')
            
            # Total records before filtering
            records_total = qs.count()
            
            # Apply search filter if search_value is provided
            if search_value:
                qs = qs.filter(
                    Q(first_name__icontains=search_value) |
                    Q(last_name__icontains=search_value) |
                    Q(email__icontains=search_value) |
                    Q(user_role__icontains=search_value)
                )

            # Total records after filtering
            records_filtered = qs.count()

            # Apply ordering
            order_column_index = request.GET.get('order[0][column]', 0)
            order_dir = request.GET.get('order[0][dir]', 'asc')
            
            # Map column indices to field names
            order_columns = ['first_name', 'last_name', 'user_role', 'email', 'user_status']
            if order_column_index and int(order_column_index) < len(order_columns):
                order_field = order_columns[int(order_column_index)]
                if order_dir == 'desc':
                    order_field = f'-{order_field}'
                qs = qs.order_by(order_field)

            # Apply pagination
            qs = qs[start:start + length]

            serializer = OrganisationContactSerializer(qs,many=True)

            # return Response(serializer.data)
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data
            })
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def validate_pins(self, request, *args, **kwargs):
        try:
            self.allow_external = True
            instance = self.get_object()
            serializer = OrganisationPinCheckSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            ret = instance.validate_pins(serializer.validated_data['pin1'],serializer.validated_data['pin2'],request)

            if ret == None:
                # user has already been to this organisation - don't add again
                data = {'valid': ret}
                return Response({'valid' : 'User already exists'})

            data = {'valid': ret}
            if data['valid']:
                # Notify each Admin member of request.
                instance.send_organisation_request_link_notification(request)
            return Response(data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    # @detail_route(methods=['POST',])
    # def unlink_user(self, request, *args, **kwargs):
    #     try:
    #         instance = self.get_object()
    #         serializer = OrganisationUnlinkUserSerializer(data=request.data)
    #         serializer.is_valid(raise_exception=True)
    #         try:
    #             instance.delegates.get(id=request.user.id)
    #         except EmailUser.DoesNotExist:
    #             raise serializers.ValidationError('You are not permitted to perform this operation since you are not a member of this organisation.')
    #         instance.unlink_user(serializer.validated_data['user_obj'],request)
    #         serializer = self.get_serializer(instance)
    #         return Response(serializer.data);
    #     except serializers.ValidationError:
    #         print(traceback.print_exc())
    #         raise
    #     except ValidationError as e:
    #         print(traceback.print_exc())
    #         if hasattr(e,'error_dict'):
    #             raise serializers.ValidationError(repr(e.error_dict))
    #         else:
    #             raise serializers.ValidationError(repr(e[0].encode('utf-8')))
    #     except Exception as e:
    #         print(traceback.print_exc())
    #         raise serializers.ValidationError(str(e)) 

    @action(methods=['POST', ], detail=True)
    def accept_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email=serializer.validated_data['email'].lower()
            )
            instance.accept_user(user_obj, request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST', ], detail=True)
    def accept_declined_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email=serializer.validated_data['email'].lower()
            )
            instance.accept_declined_user(user_obj, request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['POST',], detail=True)
    def decline_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.decline_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['POST',], detail=True)
    def unlink_user(self, request, *args, **kwargs):
        try:
            self.allow_external = True
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.unlink_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def make_admin_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.make_admin_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def make_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.make_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def make_consultant(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.make_consultant(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['POST',], detail=True)
    def suspend_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.suspend_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['POST',], detail=True)
    def reinstate_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.reinstate_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['POST',], detail=True)
    def relink_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = OrgUserAcceptSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_obj = EmailUser.objects.get(
                email = serializer.validated_data['email'].lower()
                )
            instance.relink_user(user_obj,request)
            serializer = self.get_serializer(instance)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['GET',], detail=True, permission_classes=[InternalOrganisationPermission],)
    def action_log(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            queryset = instance.action_logs.all()

            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')

            records_total = queryset.count()

            if search_value:
                queryset = queryset.filter(
                    Q(what__icontains=search_value)
                    | Q(who__first_name__icontains=search_value)
                    | Q(who__last_name__icontains=search_value)
                    | Q(who__email__icontains=search_value)
                )

            records_filtered = queryset.count()

            order_column_index = request.GET.get('order[0][column]', 3)
            order_dir = request.GET.get('order[0][dir]', 'desc')
            order_columns = {
                0: 'who__first_name',
                1: 'what',
                2: 'when',
            }
            order_field = order_columns.get(int(order_column_index), 'when')
            if order_dir == 'desc':
                order_field = f'-{order_field}'
            queryset = queryset.order_by(order_field)

            queryset = queryset[start:start + length]
            serializer = OrganisationActionSerializer(queryset, many=True)
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data,
            })

        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True)
    def proposals(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            qs = instance.proposals.all()
            serializer = DTProposalSerializer(qs,many=True)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[InternalOrganisationPermission],)
    def comms_log(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            queryset = instance.comms_logs.all()

            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')

            records_total = queryset.count()

            if search_value:
                queryset = queryset.filter(
                    Q(type__icontains=search_value)
                    | Q(to__icontains=search_value)
                    | Q(cc__icontains=search_value)
                    | Q(fromm__icontains=search_value)
                    | Q(subject__icontains=search_value)
                    | Q(text__icontains=search_value)
                )

            records_filtered = queryset.count()

            order_column_index = request.GET.get('order[0][column]', 8)
            order_dir = request.GET.get('order[0][dir]', 'desc')
            order_columns = {
                0: 'created',
                1: 'type',
                2: 'to',
                3: 'cc',
                4: 'fromm',
                5: 'subject',
                6: 'text',
            }
            order_field = order_columns.get(int(order_column_index), 'created')
            if order_dir == 'desc':
                order_field = f'-{order_field}'
            queryset = queryset.order_by(order_field)

            queryset = queryset[start:start + length]
            serializer = OrganisationCommsSerializer(queryset, many=True)
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data,
            })
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True, permission_classes=[InternalOrganisationPermission],)
    @renderer_classes((JSONRenderer,))
    def add_comms_log(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                instance = self.get_object()
                request_data = {k: v for k, v in request.data.items() if k != 'files'}
                request_data['organisation'] = u'{}'.format(instance.id)
                request_data['staff'] = u'{}'.format(request.user.id)
                serializer = OrganisationLogEntrySerializer(data=request_data)
                serializer.is_valid(raise_exception=True)
                comms = serializer.save()
                # Save the files
                for f in request.FILES.getlist("files"):
                    document = comms.documents.create(
                            name = str(f),
                            _file = f
                            )
#                for f in request.FILES:
#                    document = comms.documents.create()
#                    document.name = str(request.FILES[f])
#                    document._file = request.FILES[f]
#                    document.save()
                # End Save Documents
                
                return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    

    @action(methods=['POST',], detail=False)
    def existance(self, request, *args, **kwargs):
        try:
            serializer = OrganisationCheckSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = Organisation.existance(serializer.validated_data['abn']) 
            data.update([('user', request.user.id)])
            data.update([('abn', request.data['abn'])])
            serializer = OrganisationCheckExistSerializer(data=data)
            serializer.is_valid(raise_exception=True)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def update_details(self, request, *args, **kwargs):
        try:
            org = self.get_object()
            instance = org.organisation
            serializer = DetailsSerializer(instance,data=request.data)
            serializer.is_valid(raise_exception=True)
            org.update_organisation(request)
            instance = serializer.save()
            serializer = self.get_serializer(org)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True)
    def update_address(self, request, *args, **kwargs):
        try:
            org = self.get_object()
            instance = org.organisation
            serializer = OrganisationAddressSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            address, created = OrganisationAddress.objects.get_or_create(
                line1 = serializer.validated_data['line1'],
                locality = serializer.validated_data['locality'],
                state = serializer.validated_data['state'],
                country = serializer.validated_data['country'],
                postcode = serializer.validated_data['postcode'],
                organisation = instance
            )
            instance.postal_address = address
            org.update_address(request)
            instance.save()
            serializer = self.get_serializer(org)
            return Response(serializer.data);
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))
    
class OrganisationRequestsViewSet(viewsets.ReadOnlyModelViewSet, mixins.RetrieveModelMixin):
    queryset = OrganisationRequest.objects.all()
    serializer_class = OrganisationRequestSerializer

    def get_queryset(self):
        user = self.request.user
        if is_internal(self.request):
            qs = OrganisationRequest.objects.all().order_by('-lodgement_date')
            return qs
        elif is_customer(self.request):
            return user.organisationrequest_set.all()
        return OrganisationRequest.objects.none()


    @action(methods=['GET',], detail=False, permission_classes=[InternalOrganisationPermission])
    def datatable_list(self, request, *args, **kwargs):
        try:
            template_group = get_template_group(request)
            qs = self.get_queryset().filter(template_group=template_group)
            serializer = OrganisationRequestDTSerializer(qs, many=True)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=False, permission_classes=[InternalOrganisationPermission])
    def user_list(self, request, *args, **kwargs):
        try:
            qs = self.get_queryset().filter(requester = request.user, status='with_assessor')
            serializer = OrganisationRequestDTSerializer(qs,many=True)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['GET', ], detail=False)
    def get_pending_requests(self, request, *args, **kwargs):
        try:
            qs = self.get_queryset().filter(requester=request.user, status='with_assessor')
            serializer = OrganisationRequestDTSerializer(qs, many=True)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET', ], detail=False)
    def get_amendment_requested_requests(self, request, *args, **kwargs):
        try:
            qs = self.get_queryset().filter(requester=request.user, status='amendment_requested')
            serializer = OrganisationRequestDTSerializer(qs, many=True)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


    @action(methods=['GET',], detail=True, permission_classes=[OrganisationRequestAssessorPermission],)
    def assign_request_user(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            instance.assign_to(request.user,request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[OrganisationRequestAssessorPermission],)
    def unassign(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            instance.unassign(request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[OrganisationRequestAssessorPermission],)
    def accept(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            instance.accept(request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[InternalOrganisationPermission],)
    def amendment_request(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            instance.amendment_request(request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[OrganisationRequestAssessorPermission],)
    def decline(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            reason=''
            instance.decline(reason, request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True, permission_classes=[OrganisationRequestAssessorPermission],)
    def assign_to(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            user_id = request.data.get('user_id',None)
            user = None
            if not user_id:
                raise serializers.ValiationError('A user id is required')
            try:
                user = EmailUser.objects.get(id=user_id)
            except EmailUser.DoesNotExist:
                raise serializers.ValidationError('A user with the id passed in does not exist')
            instance.assign_to(user,request)
            serializer = OrganisationRequestSerializer(instance)
            return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[InternalOrganisationPermission])
    def action_log(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            queryset = instance.action_logs.all()

            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')

            records_total = queryset.count()

            if search_value:
                queryset = queryset.filter(
                    Q(what__icontains=search_value)
                    | Q(who__first_name__icontains=search_value)
                    | Q(who__last_name__icontains=search_value)
                    | Q(who__email__icontains=search_value)
                )

            records_filtered = queryset.count()

            order_column_index = request.GET.get('order[0][column]', 3)
            order_dir = request.GET.get('order[0][dir]', 'desc')
            order_columns = {
                0: 'who__first_name',
                1: 'what',
                2: 'when',
            }
            order_field = order_columns.get(int(order_column_index), 'when')
            if order_dir == 'desc':
                order_field = f'-{order_field}'
            queryset = queryset.order_by(order_field)

            queryset = queryset[start:start + length]
            serializer = OrganisationRequestActionSerializer(queryset,many=True)
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data,
            })
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['GET',], detail=True, permission_classes=[InternalOrganisationPermission])
    def comms_log(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            queryset = instance.comms_logs.all()

            draw = request.GET.get('draw', 1)
            start = int(request.GET.get('start', 0))
            length = int(request.GET.get('length', 10))
            search_value = request.GET.get('search[value]', '')

            records_total = queryset.count()

            if search_value:
                queryset = queryset.filter(
                    Q(type__icontains=search_value)
                    | Q(to__icontains=search_value)
                    | Q(cc__icontains=search_value)
                    | Q(fromm__icontains=search_value)
                    | Q(subject__icontains=search_value)
                    | Q(text__icontains=search_value)
                )

            records_filtered = queryset.count()

            order_column_index = request.GET.get('order[0][column]', 8)
            order_dir = request.GET.get('order[0][dir]', 'desc')
            order_columns = {
                0: 'created',
                1: 'type',
                2: 'to',
                3: 'cc',
                4: 'fromm',
                5: 'subject',
                6: 'text',
            }
            order_field = order_columns.get(int(order_column_index), 'created')
            if order_dir == 'desc':
                order_field = f'-{order_field}'
            queryset = queryset.order_by(order_field)

            queryset = queryset[start:start + length]
            serializer = OrganisationRequestCommsSerializer(queryset,many=True)
            return Response({
                'draw': draw,
                'recordsTotal': records_total,
                'recordsFiltered': records_filtered,
                'data': serializer.data,
            })
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    @action(methods=['POST',], detail=True, permission_classes=[InternalOrganisationPermission])
    @renderer_classes((JSONRenderer,))
    def add_comms_log(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                instance = self.get_object()
                request_data = {k: v for k, v in request.data.items() if k != 'files'}
                request_data['request'] = u'{}'.format(instance.id)
                request_data['staff'] = u'{}'.format(request.user.id)
                serializer = OrganisationRequestCommsSerializer(data=request_data)
                serializer.is_valid(raise_exception=True)
                comms = serializer.save()
                # Save the files
                for f in request.FILES.getlist("files"):
                    document = comms.documents.create()
                    document.name = str(f)
                    document._file = f
                    document.save()
                # End Save Documents
                
                return Response(serializer.data) 
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(handle_validation_error(e))
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))

    def create(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.validated_data['requester'] = request.user
            if request.data['role'] == 'consultant':
                # Check if consultant can be relinked to org.
                data = Organisation.existance(request.data['abn'])
                data.update([('user', request.user.id)])
                data.update([('abn', request.data['abn'])])
                existing_org = OrganisationCheckExistSerializer(data=data)
                existing_org.is_valid(raise_exception=True)
            with transaction.atomic():
                instance = serializer.save()
                # now set template_group
                template_group = get_template_group(request)
                instance.template_group = template_group
                instance.save()
                instance.log_user_action(OrganisationRequestUserAction.ACTION_LODGE_REQUEST.format(instance.id),request)
                instance.send_organisation_request_email_notification(request, template_group)
            return Response(serializer.data)
        except serializers.ValidationError:
            print(traceback.print_exc())
            raise
        except ValidationError as e:
            print(traceback.print_exc())
            # A ValidationError raised from a message list (e.g. file validation) has no error_dict
            if hasattr(e, 'error_dict'):
                error_repr = repr(e.error_dict)
            elif hasattr(e, 'message_dict'):
                error_repr = repr(e.message_dict)
            elif hasattr(e, 'messages'):
                error_repr = repr(e.messages)
            else:
                error_repr = str(e)
            raise serializers.ValidationError(error_repr)
        except Exception as e:
            print(traceback.print_exc())
            raise serializers.ValidationError(str(e))


class OrganisationAccessGroupMembers(views.APIView):
    permission_classes = [InternalOrganisationPermission]
    renderer_classes = [JSONRenderer,]
    def get(self,request, format=None):
        members = []
        group = OrganisationAccessGroup.objects.first()
        if group:
            for m in group.all_members:
                members.append({'name': m.get_full_name(),'id': m.id})
        else:
            for m in EmailUser.objects.filter(is_superuser=True,is_staff=True,is_active=True):
                members.append({'name': m.get_full_name(),'id': m.id})
        return Response(members)


class OrganisationContactViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin, mixins.DestroyModelMixin):
    serializer_class = OrganisationContactSerializer
    queryset = OrganisationContact.objects.all()
    permission_classes = [InternalOrganisationPermission]

    def get_queryset(self):
        user = self.request.user
        if is_internal(self.request):
            return OrganisationContact.objects.all()
        elif is_customer(self.request):
            user_orgs = [org.id for org in user.disturbance_organisations.all()]
            return OrganisationContact.objects.filter( Q(organisation_id__in = user_orgs) )
        return OrganisationContact.objects.none()

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """ delete an Organisation contact """
        num_admins = self.get_object().organisation.contacts.filter(is_admin=True).count()
        org_contact =  self.get_object()
        if num_admins == 1 and org_contact.is_admin:
            raise serializers.ValidationError('Cannot delete the last Organisation Admin')
        if org_contact.user_status != 'contact_form':
            raise serializers.ValidationError('Can only delete contacts that were added via Organisation Contact Details form')
        return super(OrganisationContactViewSet, self).destroy(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if 'contact_form' in request.data.get('user_status'):
            serializer.save(user_status='contact_form')
        else:
            serializer.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyOrganisationsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Organisation.objects.all()
    serializer_class = MyOrganisationsSerializer

    def get_queryset(self):
        user = self.request.user
        if is_internal(self.request):
            return Organisation.objects.all()
        elif is_customer(self.request):
            return user.disturbance_organisations.all()
        return Organisation.objects.none()

