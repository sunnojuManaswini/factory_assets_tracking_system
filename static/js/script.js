// static/js/script.js

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.remove();
            }, 300); // Wait for transition
        }, 5000);
    });

    // Image preview on asset addition/editing
    const imageInput = document.getElementById('image');
    const imagePreview = document.getElementById('image-preview');
    
    if (imageInput && imagePreview) {
        imageInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    imagePreview.src = e.target.result;
                    imagePreview.style.display = 'block';
                    
                    // Hide "no image" placeholder if it exists
                    const noImagePlaceholder = document.querySelector('.no-image');
                    if (noImagePlaceholder) {
                        noImagePlaceholder.style.display = 'none';
                    }
                }
                reader.readAsDataURL(file);
            }
        });
    }

    // Confirmation on deletion
    const deleteForms = document.querySelectorAll('.delete-form');
    deleteForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            if (confirm('Are you sure you want to delete this asset? This action cannot be undone.')) {
                this.submit();
            }
        });
    });
});
