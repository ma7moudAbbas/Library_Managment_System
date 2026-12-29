FROM odoo:20.0

# Addon is baked into the image: no bind mount is needed at runtime.
USER root
COPY docker/odoo.conf /etc/odoo/odoo.conf
COPY --chown=odoo:odoo . /mnt/extra-addons/my_library
RUN chown odoo:odoo /etc/odoo/odoo.conf

USER odoo
