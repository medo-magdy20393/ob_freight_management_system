
from werkzeug import urls
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class FreightOrder(models.Model):
    _name = 'freight.order'
    _description = 'Freight Order'

    name = fields.Char('Name', default='New', readonly=True)
    shipper_id = fields.Many2one('res.partner', 'Shipper', required=True,
                                 domain="[('customer_rank', '=', 0), ('supplier_rank', '=', 0)]",
                                 help="Shipper's Details")
    consignee_id = fields.Many2one('res.partner', 'Consignee',
                                   domain="[('customer_rank', '>', 0)]",
                                   help="Details of consignee")
    type = fields.Selection([('import', 'Import'), ('export', 'Export')],
                            'Import/Export', required=True,
                            help="Type of freight operation")
    transport_type = fields.Selection([('land', 'Land'), ('air', 'Air'),
                                       ('water', 'Water')], "Transport",
                                      help='Type of transportation',
                                      required=True)
    land_type = fields.Selection([('ltl', 'LTL'), ('ftl', 'FTL')],
                                 'Land Shipping',
                                 help="Types of shipment movement involved in Land")
    water_type = fields.Selection([('fcl', 'FCL'), ('lcl', 'LCL')],
                                  'Water Shipping',
                                  help="Types of shipment movement involved in Water")
    order_date = fields.Date('Date', default=fields.Date.today(),
                             help="Date of order")
    loading_port_id = fields.Many2one('freight.port', string="Loading Port",
                                      required=True,
                                      help="Loading port of the freight order")
    discharging_port_id = fields.Many2one('freight.port',
                                          string="Discharging Port",
                                          required=True,
                                          help="Discharging port of freight order")
    state = fields.Selection([('draft', 'Draft'), ('submit', 'Submitted'),
                              ('confirm', 'Confirmed'),
                              ('invoice', 'Invoiced'), ('done', 'Done'),
                              ('cancel', 'Cancel')], default='draft')
    clearance = fields.Boolean("Clearance")
    clearance_count = fields.Integer(compute='compute_count')
    invoice_count = fields.Integer(compute='compute_count')
    total_order_price = fields.Float('Total',
                                     compute='_compute_total_order_price',
                                     store=True)
    total_volume = fields.Float('Total Volume',
                                compute='_compute_total_order_price',
                                store=True)
    total_weight = fields.Float('Total Weight',
                                compute='_compute_total_order_price',
                                store=True)
    
    # New Shipping Fields
    acid = fields.Char('ACID', size=13, help='Unique 13-digit identifier')
    
    bl_type = fields.Selection([
    ('option1', 'Original '),
    ('option2', 'Sea Waybill '),
    ('option3', 'Surrender'),
], string='BL Type')

    mbl_confirm = fields.Selection([
    ('option1', 'Confirm release cargo  '),
    ('option2', 'Hold release cargo '),
], string='MBL Confirm')

    confirmation_date = fields.Date('Confirmation Date')
    sales_id = fields.Many2one('hr.employee', 'Salesperson')
    notify_party = fields.Text('Notify Party')
    agent_id = fields.Many2one('res.partner', 'Agent', 
                               domain="[('supplier_rank', '>', 0)]")
    ro_number = fields.Char('R/O (Release Order)', help='Serial Number per Agent - Auto-generated but can be edited manually')
    place_of_receipt = fields.Char('Place of Receipt')
    
    # Date fields
    date_of_receipt = fields.Date('Date of Receipt')
    eta = fields.Date('ETA')
    ata = fields.Date('ATA')
    pickup_from_port = fields.Date('Pickup from Port')
    return_to_port = fields.Date('Return to Port')
    mbl_arrivaldd = fields.Selection([
    ('option1', 'Released to shipper '),
    ('option2', 'Received OMBL in office '),
    ('option3', 'OMBL Printed'),
    ('option4', 'Received Sea Waybill '),
    ('option5', 'Received Surrender BL'),
], string='MBL Arrival')
    mbl_arrivald = fields.Date('MBL Arrival Date')
    
    # Documentation fields
    shipping_line_id = fields.Many2one('res.partner', 'Shipping Line',
                                       domain="[('supplier_rank', '>', 0)]")
    booking = fields.Char('Booking')
    mbl = fields.Char('MBL')
    hbl = fields.Char('HBL')
    number_of_mbl = fields.Integer('Number of MBL')
    mbl_type = fields.Selection([('prepaid', 'Prepaid'), ('collect', 'Collect')], 
                               'MBL Type')
    
    # Agent and FT fields
    agent_release_hbl = fields.Boolean('Agent Release HBL')
    agent_release_date = fields.Date('Agent Release Date')
    check_ft = fields.Boolean('Check FT (Free Time)')
    ft_date = fields.Date('FT Date')
    free_time_days = fields.Integer('Free Time Days')
    comments = fields.Text('Comments')
    order_ids = fields.One2many('freight.order.line', 'order_id')
    route_ids = fields.One2many('freight.order.routes.line', 'route_id')
    total_route_sale = fields.Float('Total Sale',
                                    compute="_compute_total_route_cost")
    service_ids = fields.One2many('freight.order.service', 'line_id')
    total_service_sale = fields.Float('Service Total Sale',
                                      compute="_compute_total_service_cost")
    expected_date = fields.Date('Expected Date')
    track_ids = fields.One2many('freight.track', 'track_id')

    @api.constrains('acid')
    def _check_acid(self):
        """Validate ACID field - must be exactly 13 digits and unique"""
        for record in self:
            if record.acid:
                if len(record.acid) != 13 or not record.acid.isdigit():
                    raise ValidationError('ACID must be exactly 13 digits')
                # Check uniqueness
                existing = self.search([('acid', '=', record.acid), ('id', '!=', record.id)])
                if existing:
                    raise ValidationError('ACID must be unique')

    @api.onchange('mbl_confirm')
    def _onchange_mbl_confirm(self):
        """Show/hide confirmation date based on MBL Confirm checkbox"""
        if not self.mbl_confirm:
            self.confirmation_date = False
            
    @api.onchange('mbl_arrivaldd')
    def _onchange_mbl_arrivaldd(self):
        """Show/hide confirmation date based on MBL Confirm checkbox"""
        if not self.mbl_arrivaldd:
            self.mbl_arrivald = False

    @api.onchange('agent_release_hbl')
    def _onchange_agent_release_hbl(self):
        """Show/hide agent release date based on checkbox"""
        if not self.agent_release_hbl:
            self.agent_release_date = False

    @api.onchange('check_ft')
    def _onchange_check_ft(self):
        """Show/hide FT date based on checkbox"""
        if not self.check_ft:
            self.ft_date = False

    @api.onchange('agent_id')
    def _onchange_agent_id(self):
        """Auto-generate R/O number based on agent"""
        if self.agent_id:
            # Only generate if R/O is empty or False
            if not self.ro_number or self.ro_number == '':
                # Find the last R/O number for this agent
                last_order = self.env['freight.order'].search([
                    ('agent_id', '=', self.agent_id.id),
                    ('ro_number', '!=', False),
                    ('ro_number', '!=', ''),
                    ('id', '!=', self.id if self.id else False)
                ], order='create_date desc', limit=1)
                
                if last_order and last_order.ro_number:
                    try:
                        # Extract the numeric part and increment
                        last_ro = int(last_order.ro_number)
                        self.ro_number = str(last_ro + 1).zfill(4)
                    except ValueError:
                        # If ro_number is not numeric, start from 1
                        self.ro_number = '0001'
                else:
                    # First R/O for this agent
                    self.ro_number = '0001'

    @api.onchange('total_weight')
    def _onchange_total_weight(self):
        """Clear volume when weight is entered"""
        if self.total_weight > 0:
            self.total_volume = 0.0

    @api.onchange('total_volume')
    def _onchange_total_volume(self):
        """Clear weight when volume is entered"""
        if self.total_volume > 0:
            self.total_weight = 0.0

    @api.depends('order_ids.total_price', 'order_ids.volume',
                 'order_ids.weight')
    def _compute_total_order_price(self):
        """Computing the price of the order"""
        for rec in self:
            rec.total_order_price = sum(rec.order_ids.mapped('total_price'))
            rec.total_volume = sum(rec.order_ids.mapped('volume'))
            rec.total_weight = sum(rec.order_ids.mapped('weight'))

    @api.depends('route_ids.sale')
    def _compute_total_route_cost(self):
        """Computing the total cost of route operation"""
        for rec in self:
            rec.total_route_sale = sum(rec.route_ids.mapped('sale'))

    @api.depends('service_ids.total_sale')
    def _compute_total_service_cost(self):
        """Computing the total cost of services"""
        for rec in self:
            rec.total_service_sale = sum(rec.service_ids.mapped('total_sale'))

    @api.model
    def create(self, vals):
        """Create Sequence and R/O Number"""
        sequence_code = 'freight.order.sequence'
        vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code)
        
        # Auto-generate R/O number if agent is set and R/O is not provided or empty
        if vals.get('agent_id'):
            ro_number = vals.get('ro_number')
            if not ro_number or ro_number == '':
                last_order = self.env['freight.order'].search([
                    ('agent_id', '=', vals['agent_id']),
                    ('ro_number', '!=', False),
                    ('ro_number', '!=', '')
                ], order='create_date desc', limit=1)
                
                if last_order and last_order.ro_number:
                    try:
                        last_ro = int(last_order.ro_number)
                        vals['ro_number'] = str(last_ro + 1).zfill(4)
                    except ValueError:
                        vals['ro_number'] = '0001'
                else:
                    vals['ro_number'] = '0001'
        
        return super(FreightOrder, self).create(vals)

    def create_custom_clearance(self):
        """Create custom clearance"""
        clearance = self.env['custom.clearance'].create({
            'name': 'CC - ' + self.name,
            'freight_id': self.id,
            'date': self.order_date,
            'loading_port_id': self.loading_port_id.id,
            'discharging_port_id': self.discharging_port_id.id,
            'agent_id': self.agent_id.id,
        })
        result = {
            'name': 'action.name',
            'type': 'ir.actions.act_window',
            'views': [[False, 'form']],
            'target': 'current',
            'res_id': clearance.id,
            'res_model': 'custom.clearance',
        }
        self.clearance = True
        return result

    def get_custom_clearance(self):
        """Get custom clearance"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Custom Clearance',
            'view_mode': 'list,form',
            'res_model': 'custom.clearance',
            'domain': [('freight_id', '=', self.id)],
            'context': "{'create': False}"
        }

    def track_order(self):
        """Track the order"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Received/Delivered',
            'view_mode': 'form',
            'target': 'new',
            'res_model': 'freight.order.track',
            'context': {
                'default_freight_id': self.id
            }
        }

    def create_agent_bill(self):
        """Create Agent Bill for Prepaid lines"""
        lines = []
        if self.order_ids:
            for order in self.order_ids.filtered(lambda x: x.how_to_pay == 'prepaid'):
                value = (0, 0, {
                    'name': order.product_id.name + ' (Prepaid)',
                    'price_unit': order.price,
                    'quantity': order.volume + order.weight,
                })
                lines.append(value)

        if self.route_ids:
            for route in self.route_ids:
                value = (0, 0, {
                    'name': route.operation_id.name + ' (Agent Service)',
                    'price_unit': route.sale,
                })
                lines.append(value)

        if self.service_ids:
            for service in self.service_ids:
                value = (0, 0, {
                    'name': service.service_id.name + ' (Agent Service)',
                    'price_unit': service.sale,
                    'quantity': service.qty
                })
                lines.append(value)

        if not lines:
            raise ValidationError('No Prepaid items found to generate Agent Bill.')

        invoice_line = {
            'move_type': 'in_invoice',  # Vendor Bill (Agent Bill)
            'partner_id': self.agent_id.id if self.agent_id else self.shipper_id.id,
            'invoice_user_id': self.env.user.id,
            'invoice_origin': self.name + ' - Agent Bill',
            'ref': self.name + ' - Prepaid Items',
            'invoice_line_ids': lines,
        }
        bill = self.env['account.move'].create(invoice_line)
        result = {
            'name': 'Agent Bill',
            'type': 'ir.actions.act_window',
            'views': [[False, 'form']],
            'target': 'current',
            'res_id': bill.id,
            'res_model': 'account.move',
        }
        return result

    def create_shipping_line_invoice(self):
        """Create Shipping Line Bill for Collect lines"""
        lines = []
        if self.order_ids:
            for order in self.order_ids.filtered(lambda x: x.how_to_pay == 'collect'):
                value = (0, 0, {
                    'name': order.product_id.name + ' (Collect)',
                    'price_unit': order.price,
                    'quantity': order.volume + order.weight,
                })
                lines.append(value)

        if not lines:
            raise ValidationError('No Collect items found to generate Shipping Line Bill.')

        invoice_line = {
            'move_type': 'in_invoice',  # Vendor Bill (Shipping Line Bill)
            'partner_id': self.shipping_line_id.id if self.shipping_line_id else self.consignee_id.id,
            'invoice_user_id': self.env.user.id,
            'invoice_origin': self.name + ' - Shipping Line Bill',
            'ref': self.name + ' - Collect Items',
            'invoice_line_ids': lines,
        }
        invoice = self.env['account.move'].create(invoice_line)
        result = {
            'name': 'Shipping Line Bill',
            'type': 'ir.actions.act_window',
            'views': [[False, 'form']],
            'target': 'current',
            'res_id': invoice.id,
            'res_model': 'account.move',
        }
        return result

    def create_invoice(self):
        """Create invoice (keep original method for compatibility)"""
        # Default behavior - create combined invoice
        lines = []
        if self.order_ids:
            for order in self.order_ids:
                value = (0, 0, {
                    'name': order.product_id.name,
                    'price_unit': order.price,
                    'quantity': order.volume + order.weight,
                })
                lines.append(value)

        if self.route_ids:
            for route in self.route_ids:
                value = (0, 0, {
                    'name': route.operation_id.name,
                    'price_unit': route.sale,
                })
                lines.append(value)

        if self.service_ids:
            for service in self.service_ids:
                value = (0, 0, {
                    'name': service.service_id.name,
                    'price_unit': service.sale,
                    'quantity': service.qty
                })
                lines.append(value)

        invoice_line = {
            'move_type': 'out_invoice',
            'partner_id': self.shipper_id.id,
            'invoice_user_id': self.env.user.id,
            'invoice_origin': self.name,
            'ref': self.name,
            'invoice_line_ids': lines,
        }
        inv = self.env['account.move'].create(invoice_line)
        result = {
            'name': 'action.name',
            'type': 'ir.actions.act_window',
            'views': [[False, 'form']],
            'target': 'current',
            'res_id': inv.id,
            'res_model': 'account.move',
        }
        self.state = 'invoice'
        return result

    def action_cancel(self):
        """Cancel the record"""
        if self.state == 'draft' and self.state == 'submit':
            self.state = 'cancel'
        else:
            raise ValidationError("You can't cancel this order")

    def get_invoice(self):
        """View the invoice"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoice',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'domain': [('ref', '=', self.name)],
            'context': "{'create': False}"
        }

    @api.depends('name')
    def compute_count(self):
        """Compute custom clearance and account move's count"""
        for rec in self:
            if rec.env['custom.clearance'].search([('freight_id', '=', rec.id)]):
                rec.clearance_count = rec.env['custom.clearance'].search_count(
                    [('freight_id', '=', rec.id)])
            else:
                rec.clearance_count = 0
            if rec.env['account.move'].search([('ref', '=', rec.name)]):
                rec.invoice_count = rec.env['account.move'].search_count(
                    [('ref', '=', rec.name)])
            else:
                rec.invoice_count = 0

    def action_submit(self):
        """Submitting order"""
        for rec in self:
            rec.state = 'submit'
            base_url = self.env['ir.config_parameter'].sudo().get_param(
                'web.base.url')
            Urls = urls.url_join(base_url, 'web#id=%(id)s&model=freight.order&view_type=form' % {'id': self.id})

            mail_content = _('Hi %s,<br>'
                             'The Freight Order %s is Submitted'
                             '<div style = "text-align: center; '
                             'margin-top: 16px;"><a href = "%s"'
                             'style = "padding: 5px 10px; font-size: 12px; '
                             'line-height: 18px; color: #FFFFFF; '
                             'border-color:#875A7B;text-decoration: none; '
                             'display: inline-block; margin-bottom: 0px; '
                             'font-weight: 400;text-align: center; '
                             'vertical-align: middle; cursor: pointer; '
                             'white-space: nowrap; background-image: none; '
                             'background-color: #875A7B; '
                             'border: 1px solid #875A7B; border-radius:3px;">'
                             'View %s</a></div>'
                             ) % (rec.agent_id.name, rec.name, Urls, rec.name)
            email_to = self.env['res.partner'].search([
                ('id', 'in', (self.shipper_id.id, self.consignee_id.id,
                              self.agent_id.id))])
            for mail in email_to:
                main_content = {
                    'subject': _('Freight Order %s is Submitted') % self.name,
                    'author_id': self.env.user.partner_id.id,
                    'body_html': mail_content,
                    'email_to': mail.email
                }
                mail_id = self.env['mail.mail'].create(main_content)
                mail_id.mail_message_id.body = mail_content
                mail_id.send()

    def action_confirm(self):
        """Confirm order"""
        for rec in self:
            clearance = self.env['custom.clearance'].search([
                ('freight_id', '=', self.id)])
            if clearance:
                if clearance.state == 'confirm':
                    rec.state = 'confirm'
                    base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                    Urls = urls.url_join(base_url, 'web#id=%(id)s&model=freight.order&view_type=form' % {'id': self.id})
                    mail_content = _('Hi %s,<br> '
                                     'The Freight Order %s is Confirmed '
                                     '<div style = "text-align: center; '
                                     'margin-top: 16px;"><a href = "%s"'
                                     'style = "padding: 5px 10px; '
                                     'font-size: 12px; line-height: 18px; '
                                     'color: #FFFFFF; border-color:#875A7B; '
                                     'text-decoration: none; '
                                     'display: inline-block; '
                                     'margin-bottom: 0px; font-weight: 400;'
                                     'text-align: center; '
                                     'vertical-align: middle; '
                                     'cursor: pointer; white-space: nowrap; '
                                     'background-image: none; '
                                     'background-color: #875A7B; '
                                     'border: 1px solid #875A7B; '
                                     'border-radius:3px;">'
                                     'View %s</a></div>'
                                     ) % (rec.agent_id.name, rec.name,
                                          Urls, rec.name)
                    email_to = self.env['res.partner'].search([
                        ('id', 'in', (self.shipper_id.id,
                                      self.consignee_id.id, self.agent_id.id))])
                    for mail in email_to:
                        main_content = {
                            'subject': _('Freight Order %s is Confirmed') % self.name,
                            'author_id': self.env.user.partner_id.id,
                            'body_html': mail_content,
                            'email_to': mail.email
                        }
                        mail_id = self.env['mail.mail'].create(main_content)
                        mail_id.mail_message_id.body = mail_content
                        mail_id.send()
                elif clearance.state == 'draft':
                    raise ValidationError("the custom clearance ' %s ' is "
                                          "not confirmed" % clearance.name)
            else:
                raise ValidationError("Create a custom clearance for %s" % rec.name)

            for line in rec.order_ids:
                line.container_id.state = 'reserve'

    def action_done(self):
        """Mark order as done"""
        for rec in self:
            base_url = self.env['ir.config_parameter'].sudo().get_param(
                'web.base.url')
            Urls = urls.url_join(base_url, 'web#id=%(id)s&model=freight.order&view_type=form' % {'id': self.id})

            mail_content = _('Hi %s,<br>'
                             'The Freight Order %s is Completed'
                             '<div style = "text-align: center; '
                             'margin-top: 16px;"><a href = "%s"'
                             'style = "padding: 5px 10px; font-size: 12px; '
                             'line-height: 18px; color: #FFFFFF; '
                             'border-color:#875A7B;text-decoration: none; '
                             'display: inline-block; '
                             'margin-bottom: 0px; font-weight: 400;'
                             'text-align: center; vertical-align: middle; '
                             'cursor: pointer; white-space: nowrap; '
                             'background-image: none; '
                             'background-color: #875A7B; '
                             'border: 1px solid #875A7B; border-radius:3px;">'
                             'View %s</a></div>'
                             ) % (rec.agent_id.name, rec.name, Urls, rec.name)
            email_to = self.env['res.partner'].search([
                ('id', 'in', (self.shipper_id.id, self.consignee_id.id,
                              self.agent_id.id))])
            for mail in email_to:
                main_content = {
                    'subject': _('Freight Order %s is completed') % self.name,
                    'author_id': self.env.user.partner_id.id,
                    'body_html': mail_content,
                    'email_to': mail.email
                }
                mail_id = self.env['mail.mail'].create(main_content)
                mail_id.mail_message_id.body = mail_content
                mail_id.send()
            self.state = 'done'

            for line in rec.order_ids:
                line.container_id.state = 'available'


class FreightOrderLine(models.Model):
    _name = 'freight.order.line'
    _description = 'Freight Order Line'

    order_id = fields.Many2one('freight.order')
    container_id = fields.Many2one('freight.container', string='Container',
                                   domain="[('state', '=', 'available')]")
    product_id = fields.Many2one('product.product', string='Goods')
    billing_type = fields.Selection([('weight', 'Weight'),
                                     ('volume', 'Volume')], string="Billing On")
    pricing_id = fields.Many2one('freight.price', string='Pricing')
    price = fields.Float('Unit Price')
    total_price = fields.Float('Total Price')
    volume = fields.Float('Volume')
    weight = fields.Float('Weight')
    
    # New fields for Order Line Enhancements
    container_teu = fields.Selection(related='container_id.teu', string='TEU', store=True, readonly=True)
    mbl_freight_term = fields.Selection([('prepaid', 'Prepaid'), ('collect', 'Collect')],
                                        string='MBL Freight Term')
    how_to_pay = fields.Selection([('prepaid', 'Prepaid'), ('collect', 'Collect')],
                                  string='How to Pay')

    @api.onchange('weight')
    def _onchange_weight(self):
        """Clear volume when weight is entered and make it readonly"""
        if self.weight and self.weight > 0:
            if self.volume and self.volume > 0:
                self.volume = 0.0

    @api.onchange('volume')
    def _onchange_volume(self):
        """Clear weight when volume is entered and make it readonly"""
        if self.volume and self.volume > 0:
            if self.weight and self.weight > 0:
                self.weight = 0.0

    @api.constrains('weight', 'volume')
    def _check_weight_volume_exclusive(self):
        """Ensure weight and volume are mutually exclusive"""
        for record in self:
            if record.weight and record.weight > 0 and record.volume and record.volume > 0:
                raise ValidationError(
                    'Weight and Volume cannot both have values. Please use either Weight OR Volume, not both. Clear one field before entering the other.'
                )

    @api.onchange('how_to_pay')
    def _onchange_how_to_pay(self):
        """Set billing logic based on How to Pay selection"""
        # Prepaid: Line will be included in Agent Bill (Vendor Bill)
        # Collect: Line will be included in Shipping Line Invoice (Customer Invoice)
        pass

    @api.constrains('weight')
    def _check_weight(self):
        """Checking the weight of containers"""
        for rec in self:
            if rec.container_id and rec.billing_type:
                if rec.billing_type == 'weight':
                    if rec.container_id.weight < rec.weight:
                        raise ValidationError(
                            'The weight is must be less '
                            'than or equal to %s' % (rec.container_id.weight))

    @api.constrains('volume')
    def _check_volume(self):
        """Checking the volume of containers"""
        for rec in self:
            if rec.container_id and rec.billing_type:
                if rec.billing_type == 'volume':
                    if rec.container_id.volume < rec.volume:
                        raise ValidationError(
                            'The volume is must be less '
                            'than or equal to %s' % (rec.container_id.volume))

    @api.onchange('pricing_id', 'billing_type')
    def onchange_price(self):
        """Calculate the weight and volume of container"""
        for rec in self:
            if rec.billing_type == 'weight':
                rec.volume = 0.00
                rec.price = rec.pricing_id.weight
            elif rec.billing_type == 'volume':
                rec.weight = 0.00
                rec.price = rec.pricing_id.volume

    @api.onchange('pricing_id', 'billing_type', 'volume', 'weight', 'price')
    def onchange_total_price(self):
        """Calculate sub total price"""
        for rec in self:
            if rec.billing_type and rec.price:
                if rec.billing_type == 'weight':
                    rec.total_price = rec.weight * rec.price
                elif rec.billing_type == 'volume':
                    rec.total_price = rec.volume * rec.price


class FreightOrderRouteLine(models.Model):
    _name = 'freight.order.routes.line'
    _description = 'Freight Order Routes Line'

    route_id = fields.Many2one('freight.order')
    operation_id = fields.Many2one('freight.routes', required=True)
    source_loc = fields.Many2one('freight.port', 'Source Location')
    destination_loc = fields.Many2one('freight.port', 'Destination Location')
    transport_type = fields.Selection([('land', 'Land'), ('air', 'Air'),
                                       ('water', 'Water')], "Transport",
                                      required=True)
    sale = fields.Float('Sale')

    @api.onchange('operation_id', 'transport_type')
    def _onchange_operation_id(self):
        """calculate the price of route operation"""
        for rec in self:
            if rec.operation_id and rec.transport_type:
                if rec.transport_type == 'land':
                    rec.sale = rec.operation_id.land_sale
                elif rec.transport_type == 'air':
                    rec.sale = rec.operation_id.air_sale
                elif rec.transport_type == 'water':
                    rec.sale = rec.operation_id.water_sale


class FreightOrderServiceLine(models.Model):
    _name = 'freight.order.service'
    _description = 'Freight Order Service'

    line_id = fields.Many2one('freight.order')
    service_id = fields.Many2one('freight.service', required=True)
    partner_id = fields.Many2one('res.partner', string="Vendor")
    qty = fields.Float('Quantity')
    cost = fields.Float('Cost')
    sale = fields.Float('Sale')
    total_sale = fields.Float('Total Sale')

    @api.onchange('service_id', 'partner_id')
    def _onchange_partner_id(self):
        """Calculate the price of services"""
        for rec in self:
            if rec.service_id:
                if rec.partner_id:
                    if rec.service_id.line_ids:
                        for service in rec.service_id.line_ids:
                            if rec.partner_id == service.partner_id:
                                rec.sale = service.sale
                            else:
                                rec.sale = rec.service_id.sale_price
                    else:
                        rec.sale = rec.service_id.sale_price
                else:
                    rec.sale = rec.service_id.sale_price

    @api.onchange('qty', 'sale')
    def _onchange_qty(self):
        """Calculate the subtotal of route operation"""
        for rec in self:
            rec.total_sale = rec.qty * rec.sale


class Tracking(models.Model):
    _name = 'freight.track'
    _description = 'Freight Track'

    source_loc = fields.Many2one('freight.port', 'Source Location')
    destination_loc = fields.Many2one('freight.port', 'Destination Location')
    transport_type = fields.Selection([('land', 'Land'), ('air', 'Air'),
                                       ('water', 'Water')], "Transport")
    track_id = fields.Many2one('freight.order')
    date = fields.Date('Date')
    type = fields.Selection([('received', 'Received'),
                             ('delivered', 'Delivered')], 'Received/Delivered')
