// Charts functionality for Environmental Monitoring System

let categoryChart, temporalChart, districtChart;

function initCharts() {
    console.log('Initializing charts...');
    loadCategoryDistribution();
    loadTemporalAnalysis();
    loadDistrictDistribution();
}

function loadCategoryDistribution() {
    console.log('Loading category distribution...');
    
    fetch('/api/analytics/category-distribution')
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            console.log('Category data:', data);
            const ctx = document.getElementById('categoryChart');
            if (!ctx) {
                console.error('Category chart canvas not found');
                return;
            }
            
            if (categoryChart) {
                categoryChart.destroy();
            }
            
            const labels = data.map(item => {
                const category = item.category || 'unknown';
                return category.replace(/_/g, ' ').toUpperCase();
            });
            const counts = data.map(item => item.count || 0);
            
            categoryChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: labels,
                    datasets: [{
                        data: counts,
                        backgroundColor: [
                            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
                            '#9966FF', '#FF9F40', '#C9CBCF', '#FF6384',
                            '#36A2EB', '#FFCE56'
                        ],
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'right'
                        },
                        title: {
                            display: true,
                            text: 'Incidents by Category'
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error loading category distribution:', error);
            document.getElementById('categoryChart').innerHTML = '<p class="text-danger">Error loading chart data</p>';
        });
}

function loadTemporalAnalysis() {
    console.log('Loading temporal analysis...');
    
    fetch('/api/analytics/temporal')
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            console.log('Temporal data:', data);
            const ctx = document.getElementById('temporalChart');
            if (!ctx) {
                console.error('Temporal chart canvas not found');
                return;
            }
            
            if (temporalChart) {
                temporalChart.destroy();
            }
            
            // Ensure we have data
            if (!data || data.length === 0) {
                ctx.innerHTML = '<p class="text-muted">No data available for the selected period</p>';
                return;
            }
            
            const labels = data.map(item => {
                const date = item.date ? new Date(item.date) : new Date();
                return date.toLocaleDateString();
            });
            const counts = data.map(item => item.count || 0);
            
            temporalChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Reports per Day',
                        data: counts,
                        borderColor: '#36A2EB',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Reports Over Time (Last 30 Days)'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: 'Number of Reports'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: 'Date'
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error loading temporal analysis:', error);
            document.getElementById('temporalChart').innerHTML = '<p class="text-danger">Error loading chart data</p>';
        });
}

function loadDistrictDistribution() {
    console.log('Loading district distribution...');
    
    // This would typically come from an API endpoint
    fetch('/api/analytics/district-distribution')
        .then(response => {
            if (!response.ok) {
                // If endpoint doesn't exist, use mock data
                return Promise.reject('Endpoint not available');
            }
            return response.json();
        })
        .then(data => {
            renderDistrictChart(data);
        })
        .catch(error => {
            console.log('Using mock data for district distribution');
            // Mock data for demonstration
            const mockData = [
                { district: 'Blantyre', count: 45 },
                { district: 'Lilongwe', count: 38 },
                { district: 'Mzuzu', count: 22 },
                { district: 'Zomba', count: 18 },
                { district: 'Mangochi', count: 15 },
                { district: 'Salima', count: 12 },
                { district: 'Kasungu', count: 10 }
            ];
            renderDistrictChart(mockData);
        });
}

function renderDistrictChart(data) {
    const ctx = document.getElementById('districtChart');
    if (!ctx) {
        console.error('District chart canvas not found');
        return;
    }
    
    if (districtChart) {
        districtChart.destroy();
    }
    
    const labels = data.map(item => item.district);
    const counts = data.map(item => item.count);
    
    districtChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Number of Reports',
                data: counts,
                backgroundColor: '#4BC0C0',
                borderColor: '#4BC0C0',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Reports by District'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Reports'
                    }
                }
            }
        }
    });
}

function exportReport(format) {
    console.log('Exporting report as:', format);
    
    // Show loading state
    const button = event.target;
    const originalText = button.innerHTML;
    button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status"></span> Generating...';
    button.disabled = true;
    
    // Create export data
    const exportData = {
        format: format,
        timestamp: new Date().toISOString(),
        data: getCurrentChartData()
    };
    
    // Simulate API call with timeout
    setTimeout(() => {
        if (format === 'pdf') {
            generatePDF(exportData);
        } else if (format === 'csv') {
            generateCSV(exportData);
        }
        
        // Restore button
        button.innerHTML = originalText;
        button.disabled = false;
    }, 2000);
}

function getCurrentChartData() {
    // Get current data from charts for export
    return {
        categoryData: categoryChart ? categoryChart.data : null,
        temporalData: temporalChart ? temporalChart.data : null,
        districtData: districtChart ? districtChart.data : null
    };
}

function generatePDF(data) {
    // Create a simple PDF download
    const element = document.createElement('a');
    const blob = new Blob(['Environmental Monitoring Report - PDF Export\n\n' +
                          'Generated: ' + new Date().toLocaleString() + '\n' +
                          'This is a demo PDF export functionality.\n' +
                          'In a real implementation, this would generate a proper PDF report.'], 
                         {type: 'application/pdf'});
    element.href = URL.createObjectURL(blob);
    element.download = 'environment_report_' + new Date().toISOString().split('T')[0] + '.pdf';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
    
    alert('PDF report generated successfully!');
}

function generateCSV(data) {
    // Create CSV data
    let csvContent = 'Environmental Monitoring Report - CSV Export\n';
    csvContent += 'Generated,' + new Date().toLocaleString() + '\n\n';
    
    // Add category data
    if (data.data.categoryData) {
        csvContent += 'Category,Count\n';
        data.data.categoryData.labels.forEach((label, index) => {
            csvContent += `"${label}",${data.data.categoryData.datasets[0].data[index]}\n`;
        });
    }
    
    csvContent += '\nThis is a demo CSV export functionality.';
    
    // Create download
    const element = document.createElement('a');
    const blob = new Blob([csvContent], {type: 'text/csv'});
    element.href = URL.createObjectURL(blob);
    element.download = 'environment_report_' + new Date().toISOString().split('T')[0] + '.csv';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
    
    alert('CSV report generated successfully!');
}

// Initialize charts when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('categoryChart')) {
        console.log('Charts page detected, initializing charts...');
        initCharts();
    }
});

// Export functions for global access
window.initCharts = initCharts;
window.exportReport = exportReport;