import os
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy import func, desc, and_
import json

from config import Config
from models import db, User, IncidentReport, SystemLog, IncidentCategory
from forms import LoginForm, RegistrationForm, IncidentReportForm, AdminReportUpdateForm
from nlp_model import NLPClassifier

# Initialize extensions
nlp_classifier = NLPClassifier()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    # Setup login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = 'Please log in to access this page.'
    
    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))
    
    # Helper functions
    def allowed_file(filename):
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    
    def log_action(action, ip_address=None):
        log = SystemLog(
            user_id=current_user.id if current_user.is_authenticated else None,
            action=action,
            ip_address=ip_address or request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
    
    # Routes
    @app.route('/')
    def index():
        """Landing page for unauthenticated users"""
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('citizen_dashboard'))
        
        # Get recent public reports for the landing page (last 7 days)
        one_week_ago = datetime.utcnow() - timedelta(days=7)
        recent_reports = IncidentReport.query.filter(
            IncidentReport.created_at >= one_week_ago,
            IncidentReport.status.in_(['verified', 'resolved'])
        ).order_by(desc(IncidentReport.created_at)).limit(6).all()
        
        # Get some statistics for the landing page
        total_reports = IncidentReport.query.count()
        resolved_reports = IncidentReport.query.filter_by(status='resolved').count()
        active_districts = db.session.query(IncidentReport.district).distinct().count()
        
        return render_template('landing.html', 
                             recent_reports=recent_reports,
                             total_reports=total_reports,
                             resolved_reports=resolved_reports,
                             active_districts=active_districts)

    @app.route('/about')
    def about():
        """About page"""
        return render_template('about.html')

    @app.route('/public/reports')
    def public_reports():
        """Public reports page"""
        page = request.args.get('page', 1, type=int)
        reports = IncidentReport.query.filter(
            IncidentReport.status.in_(['verified', 'resolved'])
        ).order_by(desc(IncidentReport.created_at)).paginate(
            page=page, per_page=12, error_out=False
        )
        
        return render_template('public_reports.html', reports=reports)

    # Authentication routes
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(username=form.username.data).first()
            
            if user is None or not user.check_password(form.password.data):
                flash('Invalid username or password', 'danger')
                return redirect(url_for('login'))
            
            if not user.is_active:
                flash('Account is deactivated', 'danger')
                return redirect(url_for('login'))
            
            login_user(user, remember=form.remember_me.data)
            log_action(f'User logged in: {user.username}')
            
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('index')
            
            return redirect(next_page)
        
        return render_template('auth/login.html', form=form)

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        
        form = RegistrationForm()
        if form.validate_on_submit():
            user = User(
                username=form.username.data,
                email=form.email.data,
                district=form.district.data
            )
            user.set_password(form.password.data)
            
            db.session.add(user)
            db.session.commit()
            
            log_action(f'New user registered: {user.username}')
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        
        return render_template('auth/register.html', form=form)

    @app.route('/logout')
    def logout():
        log_action(f'User logged out: {current_user.username}')
        logout_user()
        return redirect(url_for('index'))
    
    # Citizen routes
    @app.route('/citizen/dashboard')
    @login_required
    def citizen_dashboard():
        if current_user.role != 'citizen':
            return redirect(url_for('admin_dashboard'))
        
        user_reports = IncidentReport.query.filter_by(user_id=current_user.id).order_by(desc(IncidentReport.created_at)).limit(5).all()
        
        stats = {
            'total': IncidentReport.query.filter_by(user_id=current_user.id).count(),
            'pending': IncidentReport.query.filter_by(user_id=current_user.id, status='pending').count(),
            'verified': IncidentReport.query.filter_by(user_id=current_user.id, status='verified').count(),
            'resolved': IncidentReport.query.filter_by(user_id=current_user.id, status='resolved').count()
        }
        
        return render_template('citizen/dashboard.html', reports=user_reports, stats=stats)

    @app.route('/citizen/report', methods=['GET', 'POST'])
    @login_required
    def report_incident():
        if current_user.role != 'citizen':
            return redirect(url_for('admin_dashboard'))
        
        form = IncidentReportForm()
        
        if form.validate_on_submit():
            try:
                # Classify incident using NLP
                category, confidence = nlp_classifier.classify_incident(
                    form.title.data, 
                    form.description.data
                )
                
                # Handle file upload
                photo_filename = None
                if form.photo.data:
                    file = form.photo.data
                    if file and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        photo_filename = f"{current_user.id}_{timestamp}_{filename}"
                        file_path = os.path.join(app.config['UPLOAD_FOLDER'], photo_filename)
                        
                        # Ensure upload directory exists
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        file.save(file_path)
                
                # Validate coordinates
                try:
                    latitude = float(form.latitude.data)
                    longitude = float(form.longitude.data)
                except (ValueError, TypeError):
                    flash('Invalid location coordinates', 'danger')
                    return render_template('citizen/report.html', form=form)
                
                # Create incident report
                report = IncidentReport(
                    title=form.title.data,
                    description=form.description.data,
                    category=category,
                    confidence_score=confidence,
                    latitude=latitude,
                    longitude=longitude,
                    district=current_user.district,
                    photo_path=photo_filename,
                    user_id=current_user.id
                )
                
                db.session.add(report)
                db.session.commit()
                
                log_action(f'Report submitted: {report.title}')
                flash('Incident reported successfully!', 'success')
                return redirect(url_for('citizen_dashboard'))
                
            except Exception as e:
                db.session.rollback()
                print(f"Error submitting report: {e}")
                flash('Error submitting report. Please try again.', 'danger')
        
        return render_template('citizen/report.html', form=form)

    @app.route('/citizen/history')
    @login_required
    def report_history():
        if current_user.role != 'citizen':
            return redirect(url_for('admin_dashboard'))
        
        page = request.args.get('page', 1, type=int)
        reports = IncidentReport.query.filter_by(user_id=current_user.id)\
            .order_by(desc(IncidentReport.created_at))\
            .paginate(page=page, per_page=10, error_out=False)
        
        return render_template('citizen/history.html', reports=reports)

    @app.route('/citizen/map')
    @login_required
    def citizen_map():
        if current_user.role != 'citizen':
            return redirect(url_for('admin_dashboard'))
        
        return render_template('citizen/map.html')
    
    # Admin routes
    @app.route('/admin/dashboard')
    @login_required
    def admin_dashboard():
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        # Statistics
        total_reports = IncidentReport.query.count()
        pending_reports = IncidentReport.query.filter_by(status='pending').count()
        verified_reports = IncidentReport.query.filter_by(status='verified').count()
        resolved_reports = IncidentReport.query.filter_by(status='resolved').count()
        
        # User statistics
        total_users = User.query.count()
        admin_users = User.query.filter_by(role='admin').count()
        citizen_users = User.query.filter_by(role='citizen').count()
        active_users = User.query.filter_by(is_active=True).count()
        
        # Recent reports
        recent_reports = IncidentReport.query.order_by(desc(IncidentReport.created_at)).limit(5).all()
        
        # Category distribution
        category_stats = db.session.query(
            IncidentReport.category, 
            func.count(IncidentReport.id)
        ).group_by(IncidentReport.category).all()
        
        # District statistics
        district_stats = []
        districts = db.session.query(IncidentReport.district).distinct().all()
        for district in districts:
            district_name = district[0]
            total = IncidentReport.query.filter_by(district=district_name).count()
            pending = IncidentReport.query.filter_by(district=district_name, status='pending').count()
            resolved = IncidentReport.query.filter_by(district=district_name, status='resolved').count()
            
            district_stats.append({
                'name': district_name,
                'total': total,
                'pending': pending,
                'resolved': resolved
            })
        
        return render_template('admin/dashboard.html',
                            total_reports=total_reports,
                            pending_reports=pending_reports,
                            verified_reports=verified_reports,
                            resolved_reports=resolved_reports,
                            total_users=total_users,
                            admin_users=admin_users,
                            citizen_users=citizen_users,
                            active_users=active_users,
                            recent_reports=recent_reports,
                            category_stats=category_stats,
                            district_stats=district_stats)

    @app.route('/admin/reports')
    @login_required
    def admin_reports():
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        page = request.args.get('page', 1, type=int)
        status_filter = request.args.get('status', 'all')
        district_filter = request.args.get('district', 'all')
        
        query = IncidentReport.query
        
        if status_filter != 'all':
            query = query.filter_by(status=status_filter)
        if district_filter != 'all':
            query = query.filter_by(district=district_filter)
        
        reports = query.order_by(desc(IncidentReport.created_at))\
            .paginate(page=page, per_page=10, error_out=False)
        
        return render_template('admin/reports.html', 
                            reports=reports,
                            status_filter=status_filter,
                            district_filter=district_filter)

    @app.route('/admin/report/<int:report_id>', methods=['GET', 'POST'])
    @login_required
    def admin_report_detail(report_id):
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        report = IncidentReport.query.get_or_404(report_id)
        form = AdminReportUpdateForm()
        
        if form.validate_on_submit():
            report.status = form.status.data
            report.admin_notes = form.admin_notes.data
            report.verified_by = current_user.id
            report.verified_at = datetime.utcnow()
            
            db.session.commit()
            
            log_action(f'Report {report_id} updated to {form.status.data}')
            flash('Report updated successfully!', 'success')
            return redirect(url_for('admin_reports'))
        
        elif request.method == 'GET':
            form.status.data = report.status
            form.admin_notes.data = report.admin_notes
        
        return render_template('admin/report_detail.html', report=report, form=form)

    @app.route('/admin/map')
    @login_required
    def admin_map():
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        return render_template('admin/map.html')

    @app.route('/admin/analytics')
    @login_required
    def admin_analytics():
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        return render_template('admin/analytics.html')

    @app.route('/admin/users')
    @login_required
    def admin_users():
        if current_user.role != 'admin':
            return redirect(url_for('citizen_dashboard'))
        
        page = request.args.get('page', 1, type=int)
        users = User.query.order_by(User.created_at.desc())\
            .paginate(page=page, per_page=10, error_out=False)
        
        return render_template('admin/users.html', users=users)
    
    @app.route('/api/admin/users/<int:user_id>')
    @login_required
    def api_admin_user_detail(user_id):
        """Get detailed information for a specific user"""
        if current_user.role != 'admin':
            return jsonify({'error': 'Access denied'}), 403
        
        user = User.query.get_or_404(user_id)
    
        user_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'district': user.district,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat(),
            'reports_count': user.reports.count(),
            'pending_reports': user.reports.filter_by(status='pending').count(),
            'verified_reports': user.reports.filter_by(status='verified').count(),
            'resolved_reports': user.reports.filter_by(status='resolved').count(),
            'recent_reports': []
        }
    
        # Add recent reports
        recent_reports = user.reports.order_by(desc(IncidentReport.created_at)).limit(5).all()
        for report in recent_reports:
            user_data['recent_reports'].append({
                'id': report.id,
                'title': report.title,
                'category': report.category,
                'created_at': report.created_at.isoformat()
            })
        
        return jsonify(user_data)

    @app.route('/api/admin/users/<int:user_id>/deactivate', methods=['POST'])
    @login_required
    def api_admin_deactivate_user(user_id):
        """Deactivate a user"""
        if current_user.role != 'admin':
            return jsonify({'error': 'Access denied'}), 403
        
        if current_user.id == user_id:
            return jsonify({'error': 'Cannot deactivate your own account'}), 400
        
        user = User.query.get_or_404(user_id)
        user.is_active = False
        
        db.session.commit()
        
        log_action(f'User deactivated: {user.username}')
        return jsonify({'success': True})

    @app.route('/api/admin/users/<int:user_id>/activate', methods=['POST'])
    @login_required
    def api_admin_activate_user(user_id):
        """Activate a user"""
        if current_user.role != 'admin':
            return jsonify({'error': 'Access denied'}), 403
        
        user = User.query.get_or_404(user_id)
        user.is_active = True
        
        db.session.commit()
        
        log_action(f'User activated: {user.username}')
        return jsonify({'success': True})
    
    @app.route('/admin/report/<int:report_id>/quick-update', methods=['POST'])
    @login_required
    def quick_update_report(report_id):
        if current_user.role != 'admin':
            return jsonify({'error': 'Access denied'}), 403
        
        report = IncidentReport.query.get_or_404(report_id)
        data = request.get_json()
        
        try:
            report.status = data.get('status', report.status)
            report.admin_notes = data.get('admin_notes', report.admin_notes)
            report.verified_by = current_user.id
            report.verified_at = datetime.utcnow()
            
            db.session.commit()
            
            log_action(f'Report {report_id} quick updated to {report.status}')
            return jsonify({'success': True})
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500
    
    # API routes
    @app.route('/api/reports')
    @login_required
    def api_reports():
        reports = IncidentReport.query.all()
        return jsonify([report.to_dict() for report in reports])

    @app.route('/api/analytics/category-distribution')
    @login_required
    def api_category_distribution():
        distribution = db.session.query(
            IncidentReport.category,
            func.count(IncidentReport.id)
        ).group_by(IncidentReport.category).all()
        
        return jsonify([{'category': cat, 'count': count} for cat, count in distribution])

    @app.route('/api/analytics/temporal')
    @login_required
    def api_temporal_analysis():
        # Last 30 days data
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        daily_counts = db.session.query(
            func.date(IncidentReport.created_at),
            func.count(IncidentReport.id)
        ).filter(IncidentReport.created_at >= thirty_days_ago)\
         .group_by(func.date(IncidentReport.created_at))\
         .order_by(func.date(IncidentReport.created_at)).all()
        
        return jsonify([{'date': date.isoformat(), 'count': count} for date, count in daily_counts])

    @app.route('/api/analytics/district-distribution')
    @login_required
    def api_district_distribution():
        """Get report distribution by district"""
        distribution = db.session.query(
            IncidentReport.district,
            func.count(IncidentReport.id)
        ).group_by(IncidentReport.district).all()
        
        return jsonify([{'district': district, 'count': count} for district, count in distribution])

    @app.route('/api/citizen/stats')
    @login_required
    def api_citizen_stats():
        """Get citizen-specific statistics"""
        if current_user.role != 'citizen':
            return jsonify({'error': 'Access denied'}), 403
        
        total_reports = IncidentReport.query.filter_by(user_id=current_user.id).count()
        pending_reports = IncidentReport.query.filter_by(user_id=current_user.id, status='pending').count()
        verified_reports = IncidentReport.query.filter_by(user_id=current_user.id, status='verified').count()
        resolved_reports = IncidentReport.query.filter_by(user_id=current_user.id, status='resolved').count()
        
        return jsonify({
            'total': total_reports,
            'pending': pending_reports,
            'verified': verified_reports,
            'resolved': resolved_reports
        })

    @app.route('/api/citizen/reports')
    @login_required
    def api_citizen_reports():
        """Get reports for citizen's district"""
        if current_user.role == 'admin':
            reports = IncidentReport.query.all()
        else:
            reports = IncidentReport.query.filter_by(district=current_user.district).all()
        
        return jsonify([report.to_dict() for report in reports])

    @app.route('/api/citizen/district-stats')
    @login_required
    def api_citizen_district_stats():
        """Get statistics for citizen's district"""
        if current_user.role == 'admin':
            return jsonify({'error': 'Admins should use admin endpoints'}), 403
        
        total_reports = IncidentReport.query.filter_by(district=current_user.district).count()
        user_reports = IncidentReport.query.filter_by(user_id=current_user.id).count()
        pending = IncidentReport.query.filter_by(district=current_user.district, status='pending').count()
        resolved = IncidentReport.query.filter_by(district=current_user.district, status='resolved').count()
        
        # Most common category in district
        most_common = db.session.query(
            IncidentReport.category,
            func.count(IncidentReport.id).label('count')
        ).filter(IncidentReport.district == current_user.district)\
         .group_by(IncidentReport.category)\
         .order_by(desc('count'))\
         .first()
        
        return jsonify({
            'district': current_user.district,
            'total_reports': total_reports,
            'user_reports': user_reports,
            'pending': pending,
            'resolved': resolved,
            'most_common_category': most_common[0] if most_common else None
        })

    @app.route('/api/citizen/recent-activity')
    @login_required
    def api_citizen_recent_activity():
        """Get recent activity in citizen's district"""
        if current_user.role == 'admin':
            return jsonify({'error': 'Admins should use admin endpoints'}), 403
        
        recent_reports = IncidentReport.query.filter_by(district=current_user.district)\
            .order_by(desc(IncidentReport.created_at))\
            .limit(5)\
            .all()
        
        return jsonify([{
            'id': report.id,
            'title': report.title,
            'category': report.category,
            'created_at': report.created_at.isoformat()
        } for report in recent_reports])

    @app.route('/api/report/<int:report_id>')
    @login_required
    def api_report_detail(report_id):
        """Get detailed information for a specific report"""
        report = IncidentReport.query.get_or_404(report_id)
        
        # Citizens can only view their own reports or reports in their district
        if current_user.role == 'citizen' and report.user_id != current_user.id and report.district != current_user.district:
            return jsonify({'error': 'Access denied'}), 403
        
        report_data = report.to_dict()
        report_data['admin_notes'] = report.admin_notes
        report_data['verified_at'] = report.verified_at.isoformat() if report.verified_at else None
        
        return jsonify(report_data)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    return app

# Create application instance
app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)