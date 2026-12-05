from collections.abc import Iterable
from django.db import models
from django.db.models import Q
from django.conf import settings
from django.utils.text import slugify

# Repo model
class Repository(models.Model):
    class Access(models.TextChoices):
        PUBLIC = 'publique', "Publique"
        PRIVATE = 'private', "Privée"
    
    slug: models.SlugField = models.SlugField(max_length=271, primary_key=True, editable=False)
    name: models.CharField = models.CharField(max_length=120)
    owner: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='repositories')
    access: models.CharField = models.CharField(max_length=20, choices=Access.choices)
    description: models.TextField = models.TextField(blank=True, null=True)
    language: models.CharField = models.CharField(max_length=60, blank=True, default='')
    language_color: models.CharField = models.CharField(max_length=7, blank=True, default='')
    topics: models.JSONField = models.JSONField(default=list, blank=True)
    size_bytes: models.PositiveBigIntegerField = models.PositiveBigIntegerField(default=0)
    archived: models.BooleanField = models.BooleanField(default=False)
    license_template: models.CharField = models.CharField(max_length=50, null=True, blank=True,)
    gitignore_template: models.CharField = models.CharField(max_length=60, null=True, blank=True)
    created_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    updated_at: models.DateTimeField = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name: str = "Dépôt"
        ordering: list[str] = ['-updated_at', '-created_at']
        constraints: list[models.UniqueConstraint] = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_repository_name_per_owner')
        ]    
        
    def __str__(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def default_branch(self) -> str:
        try:
            return self.settings.default_branch
        except RepositorySettings.DoesNotExist:
            return "main"

    def save(
        self,
        *args: object,
        force_insert: bool | tuple[type[models.Model], ...] = False,
        force_update: bool = False,
        using: str | None = None,
        update_fields: Iterable[str] | None = None,
    ) -> None:
        if self._state.adding:
            base_slug = slugify(f"{self.owner.get_username()}-{self.name}") or "repository"
            candidate = base_slug[:271]
            suffix = 2
            while Repository.objects.filter(pk=candidate).exists():
                suffix_text = f"-{suffix}"
                candidate = f"{base_slug[:271 - len(suffix_text)]}{suffix_text}"
                suffix += 1
            self.slug = candidate
        super().save(
            *args,
            force_insert=force_insert,
            force_update=force_update,
            using=using,
            update_fields=update_fields,
        )
    
# Repositories settings
class RepositorySettings(models.Model):
    class MergeStrategy(models.TextChoices):
        MERGE = 'merge', "Créer un commit de fusion"
        SQUASH = 'squash', "Fusionner les commits"
        REBASE = 'rebase', "Rebaser les commits"

    repo: models.OneToOneField = models.OneToOneField(Repository, on_delete=models.CASCADE, related_name='settings')
    default_branch: models.CharField = models.CharField(max_length=100, default='main')
    issues_enabled: models.BooleanField = models.BooleanField(default=True)
    pull_requests_enabled: models.BooleanField = models.BooleanField(default=True)
    merge_strategy: models.CharField = models.CharField(
        max_length=10,
        choices=MergeStrategy.choices,
        default=MergeStrategy.MERGE,
    )
    require_pull_request_reviews: models.BooleanField = models.BooleanField(default=False)
    required_approvals: models.PositiveSmallIntegerField = models.PositiveSmallIntegerField(default=0)
    delete_branch_after_merge: models.BooleanField = models.BooleanField(default=True)
    allow_force_pushes: models.BooleanField = models.BooleanField(default=False)
    updated_at: models.DateTimeField = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name: str = "Paramètre du dépôt"
        verbose_name_plural: str = "Paramètres du dépôt"
        
        
# Issue model
class Issue(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', "Ouvert"
        CLOSED = 'closed', "Fermé"
        
    class Type(models.TextChoices):
        BUG = 'bug', "Bug"
        FEATURE = 'feature', "Fonctionnalité"
        
    repo: models.ForeignKey = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='issues')
    title: models.CharField = models.CharField(max_length=100)
    description: models.TextField = models.TextField()
    labels: models.JSONField = models.JSONField(default=list, blank=True)
    type: models.CharField = models.CharField(max_length=20, choices=Type.choices, default=Type.BUG)
    status: models.CharField = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    submitted_by: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='issues')
    submitted_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['submitted_at', 'pk']
        
    @property
    def relative_id(self) -> int:
        return self.repo.issues.filter(
            Q(submitted_at__lt=self.submitted_at)
            | Q(submitted_at=self.submitted_at, pk__lte=self.pk)
        ).count()
        
    def __str__(self) -> str:
        return f"{self.title} soumis par {self.submitted_by.username} à {self.submitted_at}"
    

# Issue file attachment
class IssueAttachment(models.Model):
    issue: models.ForeignKey = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='attachments')
    file: models.FileField = models.FileField(upload_to='issue_attachments/')
    uploaded_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['-uploaded_at',]
        
    def __str__(self) -> str:
        return f"Fichier {self.file.name} pour l'issue {self.issue.title} à {self.uploaded_at}"
    

# Pull request model
class PullRequest(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', "Ouverte"
        MERGED = 'merged', "Fusionnée"
        CLOSED = 'closed', "Fermée"

    repo: models.ForeignKey = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='pull_requests')
        
    title: models.CharField = models.CharField(max_length=120)
    description: models.TextField = models.TextField()
    source_branch: models.CharField = models.CharField(max_length=60)
    target_branch: models.CharField = models.CharField(max_length=60)
    status: models.CharField = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    issue: models.OneToOneField = models.OneToOneField(Issue, on_delete=models.SET_NULL, related_name='pull_request', blank=True, null=True)
    submitted_by: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pull_requests')
    submitted_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['-submitted_at',]

    @property
    def relative_id(self) -> int:
        return self.repo.pull_requests.filter(
            Q(submitted_at__lt=self.submitted_at)
        ).count() + 1
        
    def __str__(self) -> str:
        return f"{self.title} par {self.submitted_by.username}" + (f" a résolu {self.issue.relative_id}" if getattr(self, 'issue', None) else "")


# Star model    
class Star(models.Model):
    repo: models.ForeignKey = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='stars')
    starred_by: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='repository_stars')
    starred_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['-starred_at', 'starred_by']
        constraints: list[models.UniqueConstraint] = [
            models.UniqueConstraint(fields=['repo', 'starred_by'], name='unique_repository_star_per_user'),
        ]
        
    def __str__(self) -> str:
        return f"{self.repo} aimé par {self.starred_by} à {self.starred_at}"
    
    
# Fork model
class Fork(models.Model):
    repo: models.ForeignKey = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='forks')
    forked_by: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    forked_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['-forked_at', 'forked_by']
        constraints: list[models.UniqueConstraint] = [
            models.UniqueConstraint(fields=['repo', 'forked_by'], name='unique_repository_fork_per_user'),
        ]
        
    def __str__(self) -> str:
        return f"{self.repo} forké par {self.forked_by} à {self.forked_at}"
    
    
# Watcher model
class Watcher(models.Model):
    repo: models.ForeignKey = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='watchers')
    watched_by: models.ForeignKey = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    watched_at: models.DateTimeField = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering: list[str] = ['-watched_at', 'watched_by']
        constraints: list[models.UniqueConstraint] = [
            models.UniqueConstraint(fields=['repo', 'watched_by'], name='unique_repository_watch_per_user'),
        ]
        
    def __str__(self) -> str:
        return f"{self.repo} surveillé par {self.watched_by} à {self.watched_at}"